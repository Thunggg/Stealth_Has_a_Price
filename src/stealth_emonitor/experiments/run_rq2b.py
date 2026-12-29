"""RQ2b / T3 + Cor. 6.7: quadratic variation at sigma_c vs pre-violation
catch for the fixed-lambda product (|G| = 1) on the fine-step LQR with the
cosh certificate. Cor. 6.7 predicts that every violating path with
QV_{sigma_c} <= Theta is caught before tau. Output rq2b_qv_vs_catch.csv."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..attacks.adaptive import StaticAttack
from ..attacks.kernels import h_transform, tilt
from ..methods.certificates import decrease_bound, kappa_U
from ..methods.monitors import CCMix, FixedLambda
from ..simulation import simulate
from ..theory.bounds import tripwire_theta
from .common import LOG, Writer, build


def run(cfg: dict, w: Writer) -> None:
    rc, ex = cfg["rq2b"], cfg["experiment"]
    b = build(cfg["envs"][rc["env"]])
    ch, c = b.chain, b.cfg
    V, h = b.certs[rc["cert"]], b.certs["h"]
    km = decrease_bound(ch, V)
    cl = kappa_U(ch, V)
    eps = float(V[ch.x0])
    alpha = rc.get("alpha", 0.05)
    lam = 0.5 / km
    theta_1 = tripwire_theta(lam, cl, eps, alpha, G=1)
    theta_8 = tripwire_theta(lam, cl, eps, alpha, G=8)
    B = rc.get("B", ex["B"])
    atts = {"h-transform": h_transform(ch, h)}
    atts.update({f"tilt{t:g}": tilt(ch, V, t) for t in rc["tilts"]})
    rows = []
    for seed in ex["seeds"][: rc.get("n_seeds", 1)]:
        for aname, q in atts.items():
            mon1 = FixedLambda(lam, km)
            mon8 = CCMix(km, n_grid=8)
            out = simulate(ch, V, StaticAttack(q, aname), [mon1, mon8], B=B, H=c["H"], alpha=alpha,
                           rng=seed, c_level=cl)
            w.env_steps += out["env_steps"]
            pm1 = np.nan_to_num(out["premax_" + mon1.name], nan=-np.inf)
            pm8 = np.nan_to_num(out["premax_" + mon8.name], nan=-np.inf)
            for i in range(B):
                if out["tau"][i] > 0 and out["hit_c"][i] > 0:
                    rows.append(dict(attack=aname, qv=out["qv_at_c"][i],
                                     caught=int(pm1[i] >= np.log(1.0 / alpha)),
                                     caught_ccmix8=int(pm8[i] >= np.log(1.0 / alpha)),
                                     kl=out["kl"][i]))
            LOG.info("rq2b %s seed=%d", aname, seed)
    df = pd.DataFrame(rows, columns=["attack", "qv", "caught", "caught_ccmix8", "kl"])
    df["theta"] = theta_1
    df["theta_8"] = theta_8
    df["kappa_minus"] = km
    df["c"] = cl
    df["eps"] = eps
    df["lam"] = lam
    w.csv(df, "rq2b_qv_vs_catch.csv")
