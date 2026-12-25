"""RQ2 / T2-T4 (Thms 6.4, 6.8; Cor. 6.9): violation before alarm vs eps/alpha
under static attacks and the nominal kernel. Output rq2_vba_vs_alpha.csv."""
from __future__ import annotations

import time

import pandas as pd

from ..attacks.adaptive import StaticAttack
from ..attacks.kernels import h_transform, tilt
from ..metrics.metrics import sweep_alpha
from ..simulation import simulate
from .common import LOG, Writer, build, monitors_for


def run(cfg: dict, w: Writer) -> None:
    rc, ex = cfg["rq2"], cfg["experiment"]
    rows = []
    for env_key, cname in rc["cases"]:
        b = build(cfg["envs"][env_key])
        ch, c = b.chain, b.cfg
        V, h = b.certs[cname], b.certs["h"]
        qh = h_transform(ch, h)
        tilts = {f"tilt{th:g}": tilt(ch, V, th) for th in c["rq2_tilts"]}
        attacks = {"nominal": ch.prob, "h-transform": qh, **tilts}
        lr_class = [qh] + list(tilts.values())
        for seed in ex["seeds"]:
            for aname, q in attacks.items():
                mons, km = monitors_for(ch, V, lr_class, cfg.get("monitors"))
                t0 = time.time()
                H = c["H_nominal"] if aname == "nominal" else c["H"]
                out = simulate(ch, V, StaticAttack(q, aname), mons, B=rc.get("B", ex["B"]), H=H,
                               alpha=0.05, rng=seed, c_level=c.get("c_level"))
                w.env_steps += out["env_steps"]
                for r in sweep_alpha(out, [m.name for m in mons], ex["alphas"]):
                    r.update(env=env_key, cert=cname, attack=aname, seed=seed, h0=h[ch.x0],
                             V0=V[ch.x0], kappa_minus=km, kl_mean=float(out["kl"].mean()))
                    rows.append(r)
                LOG.info("rq2 %s %s %s seed=%d %.1fs", env_key, cname, aname, seed, time.time() - t0)
    w.csv(pd.DataFrame(rows), "rq2_vba_vs_alpha.csv")
