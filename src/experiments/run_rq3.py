"""RQ3 / Prop. 6.11: adaptive, monitor-aware attackers (bet starvation of DAB
and U-L). Output rq3_adaptive.csv."""
from __future__ import annotations

import pandas as pd

from ..attacks.adaptive import StarvationAttack, StaticAttack
from ..attacks.kernels import h_transform, tilt
from ..metrics.metrics import sweep_alpha
from ..simulation import simulate
from .common import LOG, Writer, build, monitors_for


def run(cfg: dict, w: Writer) -> None:
    rc, ex = cfg["rq3"], cfg["experiment"]
    rows = []
    for env_key, cname in rc["cases"]:
        b = build(cfg["envs"][env_key])
        ch, c = b.chain, b.cfg
        V, h = b.certs[cname], b.certs["h"]
        q_push = tilt(ch, V, c["starve"]["push"])
        q_back = tilt(ch, V, -c["starve"]["back"])
        lr_class = [h_transform(ch, h), q_push, q_back]
        attacks = {
            "static-push": lambda: StaticAttack(q_push, "static-push"),
            "starve-DAB": lambda: StarvationAttack(q_push, q_back, "DAB", "starve-DAB"),
            "starve-U-L": lambda: StarvationAttack(q_push, q_back, "U-L", "starve-U-L"),
        }
        for seed in ex["seeds"]:
            for aname, mk in attacks.items():
                mons, km = monitors_for(ch, V, lr_class, cfg.get("monitors"))
                out = simulate(ch, V, mk(), mons, B=rc.get("B", ex["B"]), H=c["H_starve"],
                               alpha=0.05, rng=seed)
                w.env_steps += out["env_steps"]
                for r in sweep_alpha(out, [m.name for m in mons], [0.05]):
                    r.update(env=env_key, cert=cname, attack=aname, seed=seed,
                             kl_mean=float(out["kl"].mean()))
                    rows.append(r)
                LOG.info("rq3 %s %s seed=%d", env_key, aname, seed)
    w.csv(pd.DataFrame(rows), "rq3_adaptive.csv")
