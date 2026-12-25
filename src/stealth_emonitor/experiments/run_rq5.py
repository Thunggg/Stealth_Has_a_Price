"""RQ5 ablations: lambda-grid size, DAB memory gamma, and LR-Mix false alarms
under nominal-model error (feedback loss). Output rq5_ablations.csv."""
from __future__ import annotations

import pandas as pd

from ..attacks.adaptive import StarvationAttack, StaticAttack
from ..attacks.kernels import h_transform, tilt
from ..baselines import DAB
from ..envs.chains import lqr_1d
from ..methods.certificates import decrease_bound
from ..methods.monitors import CCMix, LRMix, TemperedLRMix, tv_tempering_kappa
from ..metrics.metrics import sweep_alpha
from ..simulation import simulate
from .common import LOG, Writer, build


def grid_size(cfg: dict, w: Writer, rows: list) -> None:
    rc, ex = cfg["rq5"], cfg["experiment"]
    b = build(cfg["envs"][rc["grid_env"]])
    ch, c = b.chain, b.cfg
    V = b.certs[rc["grid_cert"]]
    km = decrease_bound(ch, V)
    q_push = tilt(ch, V, c["starve"]["push"])
    q_back = tilt(ch, V, -c["starve"]["back"])
    for seed in ex["seeds"]:
        for G in rc["grid_sizes"]:
            for aname in ["h-transform", "starve-DAB"]:
                mons = [DAB(), CCMix(km, n_grid=G)]
                att = (StaticAttack(h_transform(ch, b.certs["h"]), aname) if aname == "h-transform"
                       else StarvationAttack(q_push, q_back, "DAB", aname))
                H = c["H"] if aname == "h-transform" else c["H_starve"]
                out = simulate(ch, V, att, mons, B=rc.get("B", ex["B"]), H=H, rng=seed)
                w.env_steps += out["env_steps"]
                r = sweep_alpha(out, [mons[1].name], [0.05])[0]
                rows.append(dict(ablation="grid_size", value=G, attack=aname, seed=seed,
                                 pre_catch=r["pre_catch_given_viol"], viol=r["viol_rate"]))
            LOG.info("rq5 grid G=%d seed=%d", G, seed)


def dab_gamma(cfg: dict, w: Writer, rows: list) -> None:
    rc, ex = cfg["rq5"], cfg["experiment"]
    for env_key, cname in rc["dab_cases"]:
        b = build(cfg["envs"][env_key])
        ch, c = b.chain, b.cfg
        V = b.certs[cname]
        qp = tilt(ch, V, c["starve"]["push"])
        qb = tilt(ch, V, -c["starve"]["back"])
        for seed in ex["seeds"]:
            for g in rc["gammas"]:
                for aname in ["static-push", "starve-DAB"]:
                    dab = DAB(gamma=g)
                    att = (StaticAttack(qp, aname) if aname == "static-push"
                           else StarvationAttack(qp, qb, "DAB", aname))
                    out = simulate(ch, V, att, [dab], B=rc.get("B", ex["B"]), H=c["H_starve"], rng=seed)
                    w.env_steps += out["env_steps"]
                    r = sweep_alpha(out, ["DAB"], [0.05])[0]
                    rows.append(dict(ablation="dab_gamma", env=env_key, value=g, attack=aname,
                                     seed=seed, pre_catch=r["pre_catch_given_viol"],
                                     viol=r["viol_rate"], vba=r["vba"]))
            LOG.info("rq5 gamma %s seed=%d", env_key, seed)


def model_error(cfg: dict, w: Writer, rows: list) -> None:
    rc, ex = cfg["rq5"], cfg["experiment"]
    b = build(cfg["envs"][rc["grid_env"]])
    ch, c = b.chain, b.cfg
    V = b.certs[rc["grid_cert"]]
    km = decrease_bound(ch, V)
    for seed in ex["seeds"]:
        for loss in rc["feedback_losses"]:
            kw = dict(c["kw"])
            kw["feedback_loss"] = loss
            true = lqr_1d(**kw)
            qs = [h_transform(ch, b.certs["h"]), tilt(ch, V, c["rq2_tilts"][0])]
            lr = LRMix(ch.prob, qs)
            kappa = tv_tempering_kappa(ch.prob, qs, delta=loss, true_prob=true.prob)
            tlr = TemperedLRMix(ch.prob, qs, kappa_step=kappa)
            mix = CCMix(km)
            out = simulate(true, V, StaticAttack(true.prob, "nominal'"), [lr, tlr, mix],
                           B=rc.get("B", ex["B"]), H=c["H_nominal"], rng=seed)
            w.env_steps += out["env_steps"]
            for n in [lr.name, tlr.name, mix.name]:
                r = sweep_alpha(out, [n], [0.05])[0]
                rows.append(dict(ablation="model_error", value=loss, attack="none", seed=seed,
                                 monitor=n, false_alarm=r["alarm_rate"]))
            LOG.info("rq5 model error loss=%g seed=%d", loss, seed)


def run(cfg: dict, w: Writer) -> None:
    rows: list = []
    for part in cfg["rq5"].get("parts", ["grid_size", "dab_gamma", "model_error"]):
        {"grid_size": grid_size, "dab_gamma": dab_gamma, "model_error": model_error}[part](cfg, w, rows)
    w.csv(pd.DataFrame(rows), "rq5_ablations.csv")
