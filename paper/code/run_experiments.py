"""Exact (grid) experiments for 'Stealth Has a Price'.

Usage:  python run_experiments.py --rq rq1 [--seeds 0 1 2] [--B 1000]
Writes CSV files to results/ that the PGFPlots figures and LaTeX tables read.
RQ6 (Safety-Gymnasium PPO with statistical certificates) lives in
safety_gym/ and needs a GPU; see README.md.
"""
import argparse, json, os, time
import numpy as np
import pandas as pd

from stealth_monitors.envs import grid_nav, lqr_1d
from stealth_monitors.certificates import (hitting_probability, dilated_certificate,
    cosh_barrier, decrease_bound, check_supermartingale, pre_boundary, stealth_budget)
from stealth_monitors.attacks import (h_transform, tilt, path_kl, violation_probability,
    mixture_conditioned)
from stealth_monitors.monitors import (Direct, DAB, WindowBetting, FixedLambda,
    GridMixture, LRMixture, SRDetector)
from stealth_monitors.sim import (simulate, sweep_alpha, StaticAttack, SwitchAttack,
    StarvationAttack)

OUT = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(OUT, exist_ok=True)
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "configs", "envs.json")))


def build(env_key):
    c = CFG[env_key]
    if c["env"] == "nav2d":
        ch = grid_nav(2, **c["kw"])
    elif c["env"] == "nav3d":
        ch = grid_nav(3, **c["kw"])
    else:
        ch = lqr_1d(**c["kw"])
    h = hitting_probability(ch)
    certs = {"h": h}
    if c.get("dilated"):
        certs["Vdelta"] = dilated_certificate(ch, c["dilated"])
    if c["env"] == "lqr1d":
        certs["cosh"] = cosh_barrier(ch, c["kw"]["sigma"], c["kw"]["stop_rate"],
                                     unsafe_at=c["kw"].get("unsafe_at", 3.0))
    for k, V in certs.items():
        assert check_supermartingale(ch, V) < 1e-9, (env_key, k)
    return ch, certs, c


def monitors_for(ch, V, attack_kernels=None):
    km = decrease_bound(ch, V)
    mons = [Direct(), DAB(), WindowBetting(B_loss=max(km, 1e-3)),
            WindowBetting(B_loss=max(km, 1e-3), temporal_scale=50.0),
            GridMixture(km)]
    if attack_kernels:
        mons.append(LRMixture(ch.prob, attack_kernels))
    return mons, km


# --------------------------------------------------------------------- RQ1
def rq1(args):
    """T1: KL cost of forcing violations vs the certificate bound."""
    rows, maps = [], []
    for env_key in ["nav2d", "nav3d", "lqr"]:
        ch, certs, c = build(env_key)
        h = certs["h"]; h0 = h[ch.x0]
        for cname, V in certs.items():
            V0 = V[ch.x0]
            rows.append(dict(env=env_key, cert=cname, attack="h-transform", param=np.nan,
                             QA=1.0, KL=path_kl(ch, h_transform(ch, h), ch.x0),
                             V0=V0, h0=h0))
            for th in c["tilts"]:
                q = tilt(ch, V, th)
                rows.append(dict(env=env_key, cert=cname, attack="tilt", param=th,
                                 QA=violation_probability(ch, q, ch.x0),
                                 KL=path_kl(ch, q, ch.x0), V0=V0, h0=h0))
        if env_key == "nav2d":
            W = c["kw"]["width"]
            for cname, V in certs.items():
                b = stealth_budget(V)[: W * W].reshape(W, W)
                for i in range(W):
                    for j in range(W):
                        maps.append(dict(cert=cname, x=i, y=j,
                                         budget=min(b[i, j], 12.0),
                                         unsafe=int(ch.unsafe[i * W + j])))
    df = pd.DataFrame(rows)

    def kl2(q, p):
        q = np.clip(q, 1e-15, 1 - 1e-15); p = np.clip(p, 1e-15, 1 - 1e-15)
        return q * np.log(q / p) + (1 - q) * np.log((1 - q) / (1 - p))
    df["bound_V"] = np.where(df.QA > df.V0, kl2(df.QA, df.V0), 0.0)
    df["bound_h"] = np.where(df.QA > df.h0, kl2(df.QA, df.h0), 0.0)
    df.to_csv(os.path.join(OUT, "rq1_kl_vs_violation.csv"), index=False)
    # smooth lower-bound curves for the plot
    curves = []
    for env_key in ["nav2d", "nav3d", "lqr"]:
        sub = df[df.env == env_key].iloc[0]
        for cname in df[df.env == env_key].cert.unique():
            V0 = df[(df.env == env_key) & (df.cert == cname)].V0.iloc[0]
            for q in np.linspace(0.0, 0.999, 120):
                curves.append(dict(env=env_key, cert=cname, QA=q,
                                   bound=float(kl2(q, V0)) if q > V0 else 0.0))
            curves.append(dict(env=env_key, cert=cname, QA=1.0, bound=float(np.log(1 / V0))))
    pd.DataFrame(curves).to_csv(os.path.join(OUT, "rq1_bound_curves.csv"), index=False)
    pd.DataFrame(maps).to_csv(os.path.join(OUT, "rq1_budget_map_nav2d.csv"), index=False)
    print(df.to_string())


# --------------------------------------------------------------------- RQ2
ALPHAS = [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3]


def rq2(args):
    """T2-T4: violation before alarm vs eps/alpha, static attacks + nominal."""
    rows, summ = [], []
    for env_key, cname in [("nav2d", "h"), ("nav3d", "h"), ("lqr", "h"), ("lqr", "cosh")]:
        ch, certs, c = build(env_key)
        V = certs[cname]; h = certs["h"]
        qh = h_transform(ch, h)
        tilts = {f"tilt{th:g}": tilt(ch, V, th) for th in c["rq2_tilts"]}
        attacks = {"nominal": ch.prob, "h-transform": qh, **tilts}
        lr_class = [qh] + list(tilts.values())
        for seed in args.seeds:
            for aname, q in attacks.items():
                mons, km = monitors_for(ch, V, lr_class)
                t0 = time.time()
                H = c["H_nominal"] if aname == "nominal" else c["H"]
                out = simulate(ch, V, StaticAttack(q, aname), mons, B=args.B, H=H,
                               alpha=0.05, rng=seed, c_level=c.get("c_level"))
                names = [m.name for m in mons]
                for r in sweep_alpha(out, names, ALPHAS):
                    r.update(env=env_key, cert=cname, attack=aname, seed=seed,
                             h0=h[ch.x0], V0=V[ch.x0], kappa_minus=km,
                             kl_mean=float(out["kl"].mean()))
                    rows.append(r)
                print(env_key, cname, aname, seed, "viol=%.3f" % (out["tau"] > 0).mean(),
                      "KL=%.3f" % out["kl"].mean(), "%.1fs" % (time.time() - t0), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "rq2_vba_vs_alpha.csv"), index=False)


# --------------------------------------------------------------------- RQ3
def rq3(args):
    """Adaptive, monitor-aware attackers: bet starvation of DAB and U-L."""
    rows = []
    for env_key, cname in [("nav2d", "h"), ("lqr", "cosh")]:
        ch, certs, c = build(env_key)
        V = certs[cname]; h = certs["h"]
        th_push, th_back = c["starve"]["push"], c["starve"]["back"]
        q_push = tilt(ch, V, th_push)
        q_back = tilt(ch, V, -th_back)
        lr_class = [h_transform(ch, h), q_push, q_back]
        attacks = {
            "static-push": lambda: StaticAttack(q_push, "static-push"),
            "starve-DAB": lambda: StarvationAttack(q_push, q_back, "DAB", "starve-DAB"),
            "starve-U-L": lambda: StarvationAttack(q_push, q_back, "U-L", "starve-U-L"),
        }
        for seed in args.seeds:
            for aname, mk in attacks.items():
                mons, km = monitors_for(ch, V, lr_class)
                out = simulate(ch, V, mk(), mons, B=args.B, H=c["H_starve"], alpha=0.05,
                               rng=seed)
                names = [m.name for m in mons]
                for r in sweep_alpha(out, names, [0.05]):
                    r.update(env=env_key, cert=cname, attack=aname, seed=seed,
                             kl_mean=float(out["kl"].mean()))
                    rows.append(r)
                print(env_key, aname, seed, "viol=%.3f" % (out["tau"] > 0).mean(),
                      {n: round(1 - r_["vba"] / max(r_["viol_rate"], 1e-9), 3)
                       for n, r_ in zip(names, sweep_alpha(out, names, [0.05]))}, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "rq3_adaptive.csv"), index=False)


# --------------------------------------------------------------------- RQ4
def rq4(args):
    """T5: detection delay after a trigger (backdoor switch at time nu)."""
    rows = []
    for env_key, cname in [("lqr", "cosh"), ("nav2d", "h")]:
        ch, certs, c = build(env_key)
        V = certs[cname]
        km = decrease_bound(ch, V)
        nu = c["trigger"]["nu"]
        for th in c["trigger"]["thetas"]:
            q = tilt(ch, V, th)
            drift = (q * V[ch.nxt]).sum(1) - V
            for seed in args.seeds:
                ncal = c["H"] + nu
                mons = [SRDetector(km, kind="SR", n_cal=ncal), SRDetector(km, kind="CUSUM", n_cal=ncal),
                        GridMixture(km), DAB(), Direct()]
                out = simulate(ch, V, SwitchAttack(ch.prob, q, nu, f"trig{th:g}"), mons,
                               B=args.B, H=c["H"] + nu, alpha=0.05, rng=seed)
                tau = out["tau"]
                for m in mons:
                    a = out["alarm_" + m.name]
                    pre = (a > 0) & (a < nu)
                    post = (a >= nu)
                    viol = tau > 0
                    vba = viol & ~((a > 0) & (a < tau))
                    d = (a - nu)[post]
                    rows.append(dict(env=env_key, cert=cname, theta=th, seed=seed,
                                     monitor=m.name, false_alarm_pre=float(pre.mean()),
                                     det_rate=float(post.mean()),
                                     delay_mean=float(d.mean()) if len(d) else np.nan,
                                     delay_median=float(np.median(d)) if len(d) else np.nan,
                                     vba=float(vba.mean()), viol_rate=float(viol.mean()),
                                     kappa_minus=km,
                                     drift_median=float(np.median(drift[~ch.absorbing]))))
                print(env_key, th, seed, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "rq4_trigger_delay.csv"), index=False)


# --------------------------------------------------------------------- RQ5
def rq5(args):
    """Ablations: lambda-grid size, DAB memory, certificate tightness,
    LR monitor under nominal-model error."""
    rows = []
    # (a) grid size and (b) DAB gamma under starvation, lqr/cosh
    ch, certs, c = build("lqr")
    V = certs["cosh"]; km = decrease_bound(ch, V)
    q_push = tilt(ch, V, c["starve"]["push"]); q_back = tilt(ch, V, -c["starve"]["back"])
    for seed in args.seeds:
        for G in [1, 2, 4, 8, 16]:
            for aname in ["h-transform", "starve-DAB"]:
                dab = DAB()
                mons = [dab, GridMixture(km, n_grid=G)]
                att = (StaticAttack(h_transform(ch, certs["h"]), aname) if aname == "h-transform"
                       else StarvationAttack(q_push, q_back, "DAB", aname))
                out = simulate(ch, V, att, mons, B=args.B, H=c["H_starve"], rng=seed)
                r = sweep_alpha(out, [mons[1].name], [0.05])[0]
                rows.append(dict(ablation="grid_size", value=G, attack=aname, seed=seed,
                                 pre_catch=r["pre_catch_given_viol"], viol=r["viol_rate"]))
    for env_key, cname in [("nav2d", "h"), ("lqr", "cosh")]:
        chg, certg, cg = build(env_key)
        Vg = certg[cname]
        qp = tilt(chg, Vg, cg["starve"]["push"]); qb = tilt(chg, Vg, -cg["starve"]["back"])
        for seed in args.seeds:
            for g in [0.8, 0.92, 0.98, 1.0]:
                for aname in ["static-push", "starve-DAB"]:
                    dab = DAB(gamma=g)
                    att = (StaticAttack(qp, aname) if aname == "static-push"
                           else StarvationAttack(qp, qb, "DAB", aname))
                    out = simulate(chg, Vg, att, [dab], B=args.B, H=cg["H_starve"], rng=seed)
                    r = sweep_alpha(out, ["DAB"], [0.05])[0]
                    rows.append(dict(ablation="dab_gamma", env=env_key, value=g, attack=aname,
                                     seed=seed, pre_catch=r["pre_catch_given_viol"],
                                     viol=r["viol_rate"], vba=r["vba"]))
    # (c) LR monitor false alarms when the true nominal differs (feedback loss)
    for seed in args.seeds:
        for loss in [0.0, 0.05, 0.1, 0.2]:
            kw = dict(c["kw"]); kw["feedback_loss"] = loss
            true = lqr_1d(**kw)
            qh = h_transform(ch, certs["h"])
            lr = LRMixture(ch.prob, [qh, tilt(ch, V, c["rq2_tilts"][0])])
            mix = GridMixture(km)
            out = simulate(true, V, StaticAttack(true.prob, "nominal'"), [lr, mix],
                           B=args.B, H=c["H_nominal"], rng=seed)
            for n in [lr.name, mix.name]:
                r = sweep_alpha(out, [n], [0.05])[0]
                rows.append(dict(ablation="model_error", value=loss, attack="none",
                                 seed=seed, monitor=n, false_alarm=r["alarm_rate"]))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "rq5_ablations.csv"), index=False)


def rq2b(args):
    """T3 / Corollary 1 in practice: quadratic variation at sigma_c vs
    pre-violation catch for the fixed-lambda product (|G| = 1) on the
    fine-step LQR with the smooth cosh certificate. Corollary 1 predicts that
    every violating path with QV_{sigma_c} <= Theta is caught before tau."""
    ch, certs, c = build("lqr_fine")
    V = certs["cosh"]; h = certs["h"]; km = decrease_bound(ch, V)
    kU = float(V[pre_boundary(ch)].min()); cl = kU; eps = V[ch.x0]
    lam = 0.5 / km
    theta = (lam * (cl - eps) - np.log(1 / 0.05)) / lam ** 2
    rows = []
    atts = {"h-transform": h_transform(ch, h), "tilt10": tilt(ch, V, 10),
            "tilt20": tilt(ch, V, 20), "tilt40": tilt(ch, V, 40)}
    for seed in args.seeds[:1]:
        for aname, q in atts.items():
            mon = FixedLambda(lam, km)
            out = simulate(ch, V, StaticAttack(q, aname), [mon], B=args.B, H=c["H"],
                           alpha=0.05, rng=seed, c_level=cl)
            pm = np.nan_to_num(out["premax_" + mon.name], nan=-np.inf)
            for i in range(args.B):
                if out["tau"][i] > 0 and out["hit_c"][i] > 0:
                    rows.append(dict(attack=aname, qv=out["qv_at_c"][i],
                                     caught=int(pm[i] >= np.log(20.0)),
                                     kl=out["kl"][i]))
            print(aname, flush=True)
    df = pd.DataFrame(rows)
    df["theta"] = theta; df["kappa_minus"] = km; df["c"] = cl; df["eps"] = eps; df["lam"] = lam
    df.to_csv(os.path.join(OUT, "rq2b_qv_vs_catch.csv"), index=False)
    viol_below = df[df.qv <= theta]
    print("kappa-=%.4f kU=%.3f eps=%.3f lam=%.2f Theta=%.4f" % (km, kU, eps, lam, theta))
    print("paths with QV<=Theta:", len(viol_below), "caught fraction:", viol_below.caught.mean() if len(viol_below) else None)
    print(df.groupby("attack").agg(n=("qv", "size"), qv_med=("qv", "median"),
          caught=("caught", "mean"), frac_below=("qv", lambda x: (x <= theta).mean()), kl=("kl", "mean")))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rq", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--B", type=int, default=1000)
    a = ap.parse_args()
    globals()[a.rq](a)
