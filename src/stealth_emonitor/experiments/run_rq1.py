"""RQ1 / T1 (Thm 6.2): KL cost of forcing violations vs the certificate bound.
Exact computation (no sampling): path KL by value iteration, violation
probability by a linear solve. Outputs rq1_kl_vs_violation.csv,
rq1_bound_curves.csv, rq1_budget_map_nav2d.csv."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..attacks.kernels import h_transform, path_kl, tilt, violation_probability
from ..methods.stealth_budget import stealth_budget_map
from .common import LOG, Writer, build, kl2


def run(cfg: dict, w: Writer) -> None:
    rc = cfg["rq1"]
    rows, maps = [], []
    for env_key in rc["envs"]:
        b = build(cfg["envs"][env_key])
        ch, certs, c = b.chain, b.certs, b.cfg
        h = certs["h"]
        h0 = h[ch.x0]
        for cname, V in certs.items():
            V0 = V[ch.x0]
            rows.append(dict(env=env_key, cert=cname, attack="h-transform", param=np.nan,
                             QA=1.0, KL=path_kl(ch, h_transform(ch, h), ch.x0), V0=V0, h0=h0))
            for th in c["tilts"]:
                q = tilt(ch, V, th)
                rows.append(dict(env=env_key, cert=cname, attack="tilt", param=th,
                                 QA=violation_probability(ch, q, ch.x0),
                                 KL=path_kl(ch, q, ch.x0), V0=V0, h0=h0))
            LOG.info("rq1 %s %s done", env_key, cname)
        if env_key == rc.get("budget_map_env") and c["env"] == "nav2d":
            W = c["kw"]["width"]
            for cname, V in certs.items():
                bm = stealth_budget_map(V).beta_V[: W * W].reshape(W, W)
                for i in range(W):
                    for j in range(W):
                        maps.append(dict(cert=cname, x=i, y=j,
                                         budget=min(bm[i, j], rc.get("budget_cap", 12.0)),
                                         unsafe=int(ch.unsafe[i * W + j])))
    df = pd.DataFrame(rows)
    df["bound_V"] = np.where(df.QA > df.V0, kl2(df.QA, df.V0), 0.0)
    df["bound_h"] = np.where(df.QA > df.h0, kl2(df.QA, df.h0), 0.0)
    w.csv(df, "rq1_kl_vs_violation.csv")
    curves = []
    for env_key in rc["envs"]:
        for cname in df[df.env == env_key].cert.unique():
            v0 = float(df[(df.env == env_key) & (df.cert == cname)].V0.iloc[0])
            for qa in np.linspace(0.0, 0.999, 120):
                curves.append(dict(env=env_key, cert=cname, QA=float(qa),
                                   bound=float(kl2(qa, v0)) if qa > v0 else 0.0))
            curves.append(dict(env=env_key, cert=cname, QA=1.0, bound=float(np.log(1 / v0))))
    w.csv(pd.DataFrame(curves), "rq1_bound_curves.csv")
    if maps:
        w.csv(pd.DataFrame(maps), "rq1_budget_map_nav2d.csv")
