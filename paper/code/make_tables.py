"""Turn results/*.csv into the CSVs read by PGFPlots and the LaTeX tables in
../tables/. Re-run after run_experiments.py; nothing is typed by hand."""
import os
import numpy as np
import pandas as pd

R = os.path.join(os.path.dirname(__file__), "results")
T = os.path.join(os.path.dirname(__file__), "..", "tables")
os.makedirs(T, exist_ok=True)
MON = ["Direct", "DAB", "U-L", "T-L", "CC-Mix-8", "LR-mix(K=3)"]
MON_TEX = {"Direct": "Direct~\\cite{cao2026anytime}", "DAB": "DAB~\\cite{cao2026anytime}",
           "U-L": "U-L~\\cite{giacobbe2026runtime}", "T-L": "T-L~\\cite{giacobbe2026runtime}",
           "CC-Mix-8": "CC-Mix (ours)", "LR-mix(K=3)": "LR-Mix (ours, model)"}


def pm(m, s, best=False, pct=True):
    f = 100 if pct else 1
    txt = f"{m*f:.1f}\\,$\\pm$\\,{s*f:.1f}" if pct else f"{m:.2f}"
    return f"\\textbf{{{txt}}}" if best else txt


# ---------------- RQ2 plot data: pre-catch under the h-transform vs eps/alpha
d = pd.read_csv(os.path.join(R, "rq2_vba_vs_alpha.csv"))
d["eps_alpha"] = d.V0 / d.alpha
d["label"] = d.env + "-" + d.cert
g = (d[d.attack == "h-transform"].groupby(["label", "monitor", "alpha"])
     .agg(eps_alpha=("eps_alpha", "first"), pre=("pre_catch_given_viol", "mean"),
          pre_sd=("pre_catch_given_viol", "std"), h0=("h0", "first")).reset_index())
g["t4"] = np.minimum(1.0, g.alpha / g.h0)
for lab in g.label.unique():
    for mon in g.monitor.unique():
        sub = g[(g.label == lab) & (g.monitor == mon)].sort_values("eps_alpha")
        sub.to_csv(os.path.join(R, f"plot_rq2_{lab}_{mon.replace('(', '').replace(')', '').replace('=', '')}.csv"), index=False)

# ---------------- main table (alpha = 0.05): two env blocks side by side
MON_SHORT = {"Direct": "Direct~\\cite{cao2026anytime}", "DAB": "DAB~\\cite{cao2026anytime}",
             "U-L": "U-L~\\cite{giacobbe2026runtime}", "T-L": "T-L~\\cite{giacobbe2026runtime}",
             "CC-Mix-8": "CC-Mix (ours)", "LR-mix(K=3)": "LR-Mix (ours, model)"}
a = 0.05


def env_block(env, cert):
    sub = d[(d.env == env) & (d.cert == cert) & (d.alpha == a)]
    atts = ["h-transform"] + sorted([x for x in sub.attack.unique() if x.startswith("tilt")],
                                    key=lambda q: float(q[4:]))
    st = {}
    for mon in MON:
        fa = sub[(sub.monitor == mon) & (sub.attack == "nominal")].alarm_rate
        v = [(fa.mean(), fa.std())]
        for att in atts:
            s2 = sub[(sub.monitor == mon) & (sub.attack == att)].pre_catch_given_viol
            v.append((s2.mean(), s2.std()))
        st[mon] = v
    best = [None] + [max(st[m][k][0] for m in MON) for k in range(1, len(atts) + 1)]
    cells = {}
    for mon in MON:
        c = [pm(*st[mon][0])]
        for k in range(1, len(atts) + 1):
            c.append(pm(*st[mon][k], best=abs(st[mon][k][0] - best[k]) < 1e-9 and st[mon][k][0] > 0))
        cells[mon] = c
    heads = ["FA$\\downarrow$"] + [("$h$-tr.$\\uparrow$" if t == "h-transform" else f"$\\theta{{=}}{t[4:]}\\uparrow$") for t in atts]
    info = ["--"] + [f"{sub[sub.attack == t].kl_mean.mean():.2f}/{100*sub[sub.attack == t].viol_rate.mean():.0f}" for t in atts]
    return dict(eps=sub.V0.iloc[0], h0=sub.h0.iloc[0], heads=heads, info=info, cells=cells)


lines = []
for (e1, c1, n1), (e2, c2, n2) in [(("nav2d", "h", "Nav-2D, $V{=}h$"), ("nav3d", "h", "Nav-3D, $V{=}h$")),
                                    (("lqr", "h", "LQR, $V{=}h$"), ("lqr", "cosh", "LQR, $V{=}\\cosh$"))]:
    A, B = env_block(e1, c1), env_block(e2, c2)
    lines.append(f" & \\multicolumn{{4}}{{c}}{{{n1}: $\\eps={A['eps']:.3g}$, $\\eps/\\alpha={A['eps']/a:.2g}$}} & "
                 f"\\multicolumn{{4}}{{c}}{{{n2}: $\\eps={B['eps']:.3g}$, $\\eps/\\alpha={B['eps']/a:.2g}$}}\\\\")
    lines.append("\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}")
    lines.append("Monitor & " + " & ".join(A["heads"] + B["heads"]) + "\\\\")
    lines.append("{\\scriptsize KL (nats)/violation (\\%)} & " + " & ".join([f"{{\\scriptsize {x}}}" for x in A["info"] + B["info"]]) + "\\\\")
    lines.append("\\midrule")
    for mon in MON:
        lines.append(f"{MON_SHORT[mon]} & " + " & ".join(A["cells"][mon] + B["cells"][mon]) + "\\\\")
    lines.append("\\midrule")
lines[-1] = "\\bottomrule"
open(os.path.join(T, "main_results_rows.tex"), "w").write("\n".join(lines) + "\n")

# ---------------- RQ3 table
d3 = pd.read_csv(os.path.join(R, "rq3_adaptive.csv"))
lines = []
for env, name in [("nav2d", "Nav-2D, $V{=}h$"), ("lqr", "LQR, $V{=}\\cosh$")]:
    sub = d3[d3.env == env]
    atts = ["static-push", "starve-DAB", "starve-U-L"]
    vi = {a: sub[sub.attack == a].viol_rate.mean() for a in atts}
    kl = {a: sub[sub.attack == a].kl_mean.mean() for a in atts}
    lines.append(f"\\multicolumn{{4}}{{l}}{{\\textit{{{name}}}}}\\\\")
    lines.append("{\\scriptsize viol.\\,/\\,KL} & " + " & ".join([f"\\scriptsize {100*vi[a]:.0f}\\%\\,/\\,{kl[a]:.1f}" for a in atts]) + "\\\\")
    lines.append("\\cmidrule(lr){1-4}")
    st = {m: [(sub[(sub.monitor == m) & (sub.attack == a)].pre_catch_given_viol.mean(),
               sub[(sub.monitor == m) & (sub.attack == a)].pre_catch_given_viol.std()) for a in atts] for m in MON}
    best = [max(st[m][k][0] for m in MON) for k in range(3)]
    for m in MON:
        cells = [pm(st[m][k][0], st[m][k][1], best=abs(st[m][k][0] - best[k]) < 1e-9 and st[m][k][0] > 0) for k in range(3)]
        lines.append(f"{MON_TEX[m]} & " + " & ".join(cells) + "\\\\")
    lines.append("\\midrule")
lines[-1] = "\\bottomrule"
open(os.path.join(T, "rq3_rows.tex"), "w").write("\n".join(lines) + "\n")

# ---------------- RQ4 rows
d4 = pd.read_csv(os.path.join(R, "rq4_trigger_delay.csv"))
lines = []
for env, name in [("lqr", "LQR, $V{=}\\cosh$, $\\nu=300$"), ("nav2d", "Nav-2D, $V{=}h$, $\\nu=20$")]:
    for th in sorted(d4[d4.env == env].theta.unique()):
        sub = d4[(d4.env == env) & (d4.theta == th)]
        lines.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{name}}}, trigger $\\theta={th:g}$ ({100*sub.viol_rate.mean():.0f}\\% violate)}}\\\\")
        for m in ["Direct", "DAB", "e-SR", "e-CUSUM", "CC-Mix-8"]:
            s = sub[sub.monitor == m]
            dm = s.delay_median.mean()
            lines.append(f"{m.replace('CC-Mix-8', 'CC-Mix (ours)').replace('e-SR', 'e-SR~\\cite{shin2024edetectors}').replace('e-CUSUM', 'e-CUSUM~\\cite{shin2024edetectors}')} & {100*s.false_alarm_pre.mean():.1f} & {100*s.det_rate.mean():.1f} & "
                         f"{('%.0f' % dm) if not np.isnan(dm) else '--'} & {100*(1 - s.vba.mean()/max(s.viol_rate.mean(),1e-9)):.1f}\\\\")
        lines.append("\\midrule")
lines[-1] = "\\bottomrule"
open(os.path.join(T, "rq4_rows.tex"), "w").write("\n".join(lines) + "\n")

# ---------------- RQ5 ablations
d5 = pd.read_csv(os.path.join(R, "rq5_ablations.csv"))
gs = d5[d5.ablation == "grid_size"].groupby(["value", "attack"]).pre_catch.agg(["mean", "std"]).reset_index()
gs.pivot(index="value", columns="attack", values="mean").reset_index().to_csv(os.path.join(R, "plot_rq5_grid.csv"), index=False)
dg = d5[d5.ablation == "dab_gamma"].groupby(["env", "value", "attack"])[["pre_catch", "viol"]].mean().reset_index()
me = d5[d5.ablation == "model_error"].groupby(["value", "monitor"]).false_alarm.agg(["mean", "std"]).reset_index()
lines = []
for v in sorted(gs.value.unique()):
    a = gs[(gs.value == v) & (gs.attack == "h-transform")]; b = gs[(gs.value == v) & (gs.attack == "starve-DAB")]
    lines.append(f"$|G|={int(v)}$ & {pm(a['mean'].iloc[0], a['std'].iloc[0])} & {pm(b['mean'].iloc[0], b['std'].iloc[0])}\\\\")
open(os.path.join(T, "rq5_grid_rows.tex"), "w").write("\n".join(lines) + "\n")
lines = []
for env in ["nav2d", "lqr"]:
    for v in sorted(dg.value.unique()):
        s = dg[(dg.env == env) & (dg.value == v)]
        sp = s[s.attack == "static-push"].iloc[0]; sv = s[s.attack == "starve-DAB"].iloc[0]
        lines.append(f"{'Nav-2D' if env=='nav2d' else 'LQR'} & {v:g} & {100*sp.pre_catch:.1f} & {100*sv.viol:.1f} & {100*sv.pre_catch:.1f}\\\\")
open(os.path.join(T, "rq5_gamma_rows.tex"), "w").write("\n".join(lines) + "\n")
lines = []
for v in sorted(me.value.unique()):
    s = me[me.value == v]
    lr = s[s.monitor.str.startswith("LR")].iloc[0]; cc = s[s.monitor.str.startswith("CC")].iloc[0]
    lines.append(f"{100*v:.0f}\\% & {pm(lr['mean'], lr['std'])} & {pm(cc['mean'], cc['std'])}\\\\")
open(os.path.join(T, "rq5_model_rows.tex"), "w").write("\n".join(lines) + "\n")

# ---------------- RQ1 rows (exact)
d1 = pd.read_csv(os.path.join(R, "rq1_kl_vs_violation.csv"))
lines = []
for env, cert, name in [("nav2d", "h", "Nav-2D"), ("nav2d", "Vdelta", "Nav-2D"), ("nav3d", "h", "Nav-3D"),
                        ("nav3d", "Vdelta", "Nav-3D"), ("lqr", "h", "LQR"), ("lqr", "cosh", "LQR")]:
    s = d1[(d1.env == env) & (d1.cert == cert)]
    ht = s[s.attack == "h-transform"].iloc[0]
    ct = {"h": "$h$", "Vdelta": "$V_\\delta$", "cosh": "$\\cosh$"}[cert]
    tl = s[s.attack == "tilt"]
    ok = bool((tl.KL >= tl.bound_V - 1e-9).all() and (tl.KL >= tl.bound_h - 1e-9).all())
    lines.append(f"{name} & {ct} & {ht.V0:.3g} & {ht.h0:.3g} & {np.log(1/ht.V0):.2f} & {np.log(1/ht.h0):.2f} & {ht.KL:.2f} & {'yes' if ok else 'no'}\\\\")
open(os.path.join(T, "rq1_rows.tex"), "w").write("\n".join(lines) + "\n")
print("tables written to", T)

# ---------------- split CSVs for PGFPlots
b = pd.read_csv(os.path.join(R, "rq1_bound_curves.csv"))
for (env, cert), g in b.groupby(["env", "cert"]):
    g[["QA", "bound"]].to_csv(os.path.join(R, f"rq1_bound_{env}_{cert}.csv"), index=False)
for (env, cert), g in d1.groupby(["env", "cert"]):
    g[g.attack == "tilt"][["QA", "KL"]].to_csv(os.path.join(R, f"rq1_pts_{env}_{cert}_tilt.csv"), index=False)
    g[g.attack == "h-transform"][["QA", "KL"]].to_csv(os.path.join(R, f"rq1_pts_{env}_{cert}_htr.csv"), index=False)
mp = pd.read_csv(os.path.join(R, "rq1_budget_map_nav2d.csv"))
mp[mp.cert == "h"].sort_values(["x", "y"])[["x", "y", "budget"]].to_csv(os.path.join(R, "rq1_map_h.csv"), index=False)
q = pd.read_csv(os.path.join(R, "rq2b_qv_vs_catch.csv"))
q[q.caught == 1][["qv", "kl"]].to_csv(os.path.join(R, "rq2b_caught.csv"), index=False)
q[q.caught == 0][["qv", "kl"]].to_csv(os.path.join(R, "rq2b_missed.csv"), index=False)
th = q.theta.iloc[0]
pd.DataFrame({"qv": [th, th], "kl": [0.3, 60]}).to_csv(os.path.join(R, "rq2b_theta.csv"), index=False)
print("Theta", th, "below-Theta caught:", q[q.qv <= th].caught.mean(), len(q[q.qv <= th]))
