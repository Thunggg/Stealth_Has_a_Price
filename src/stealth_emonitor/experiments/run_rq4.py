"""RQ4 / T5 (Thm 6.10): detection delay after a trigger (backdoor switch at
time nu). Output rq4_trigger_delay.csv."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..attacks.adaptive import TriggerAttack
from ..attacks.kernels import tilt
from ..baselines import DAB, Direct
from ..methods.certificates import decrease_bound
from ..methods.monitors import CCMix, EDetector
from ..metrics.metrics import trigger_metrics
from ..simulation import simulate
from .common import LOG, Writer, build


def run(cfg: dict, w: Writer) -> None:
    rc, ex = cfg["rq4"], cfg["experiment"]
    rows = []
    for env_key, cname in rc["cases"]:
        b = build(cfg["envs"][env_key])
        ch, c = b.chain, b.cfg
        V = b.certs[cname]
        km = decrease_bound(ch, V)
        nu = c["trigger"]["nu"]
        for th in c["trigger"]["thetas"]:
            q = tilt(ch, V, th)
            drift = (q * V[ch.nxt]).sum(1) - V
            for seed in ex["seeds"]:
                ncal = c["H"] + nu
                mons = [EDetector(km, kind="SR", n_cal=ncal), EDetector(km, kind="CUSUM", n_cal=ncal),
                        CCMix(km), DAB(), Direct()]
                out = simulate(ch, V, TriggerAttack(ch.prob, q, nu, f"trig{th:g}"), mons,
                               B=rc.get("B", ex["B"]), H=c["H"] + nu, alpha=0.05, rng=seed)
                w.env_steps += out["env_steps"]
                for m in mons:
                    r = dict(env=env_key, cert=cname, theta=th, seed=seed, monitor=m.name)
                    r.update(trigger_metrics(out, m.name, nu))
                    r.update(kappa_minus=km, drift_median=float(np.median(drift[~ch.absorbing])))
                    rows.append(r)
                LOG.info("rq4 %s theta=%g seed=%d", env_key, th, seed)
    cols = ["env", "cert", "theta", "seed", "monitor", "false_alarm_pre", "det_rate", "delay_mean",
            "delay_median", "pre_delay_median", "n_pre", "vba", "viol_rate", "kappa_minus", "drift_median"]
    w.csv(pd.DataFrame(rows)[cols], "rq4_trigger_delay.csv")
