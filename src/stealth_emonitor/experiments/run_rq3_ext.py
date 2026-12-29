"""Supplemental RQ3 extension (M2):
1. White-box adaptive attacker directly targeting CC-Mix (chooses push vs retreat
   to minimize CC-Mix expected mixture growth / maximize QV along approach).
2. Non-uniform weighted CC-Mix (e.g. weight 0.5 on Direct rho=1) vs uniform CC-Mix-8.
Output: rq3_ccmix_ext.csv (kept separate from protected rq3_adaptive.csv).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..attacks.adaptive import Attacker, StarvationAttack, StaticAttack
from ..attacks.kernels import h_transform, tilt
from ..baselines import DAB, Direct, WindowBetting
from ..methods.certificates import decrease_bound
from ..methods.monitors import CCMix, LRMix
from ..metrics.metrics import sweep_alpha
from ..simulation import simulate
from .common import LOG, Writer, build


class CCMixWhiteBoxAttack(Attacker):
    """Adaptive white-box attacker directly targeting CC-Mix.

    At each state s, inspects CC-Mix's current component log-weights ``logw``
    (exact white-box access to monitor state). Computes the exact one-step
    log-factor change under Q_push vs Q_back and picks whichever kernel induces
    smaller one-step mixture growth while maintaining high variance, falling back
    to alternating push/retreat when neither reduces immediate drift.
    """

    def __init__(self, V: np.ndarray, ch, q_push: np.ndarray, q_back: np.ndarray,
                 target_name: str = "CC-Mix-8", name: str = "starve-CCMix") -> None:
        self.V = V
        self.ch = ch
        self.qp = q_push
        self.qb = q_back
        self.tn = target_name
        self.name = name

    def kernel(self, s: np.ndarray, t: int, monitors) -> np.ndarray:
        tgt = [m for m in monitors if m.name == self.tn]
        if not tgt:
            raise ValueError(f"target {self.tn} not found")
        m = tgt[0]
        # Evaluate current mixture wealth ratio on each state's transitions under Q_push vs Q_back
        vp = self.V[s]
        vn = self.V[self.ch.nxt[s]]  # (B, A)
        d = vn - vp[:, None]         # (B, A)
        rel_lam = np.where(vp[:, None] > 0.0, m.rhos[None, :] / np.maximum(vp, 1e-12)[:, None], 0.0)
        lam = np.concatenate([np.broadcast_to(m.lams, (len(s), len(m.lams))), rel_lam], axis=1)  # (B, G)
        # Current posterior weights w_g proportional to exp(logw_g)
        lw = m.logw - m.logw.max(axis=1, keepdims=True)
        if m.log_weights is not None:
            lw = lw + m.log_weights[None, :]
        w = np.exp(lw)
        w = w / w.sum(axis=1, keepdims=True)  # (B, G)
        # One-step expected mixture multiplier E_{Q}[sum_g w_g (1 + lam_g D)]: (B, A, G) * (B, 1, G) -> (B, A)
        factors = np.maximum(1.0 + lam[:, None, :] * d[:, :, None], 1e-300)
        e_mult_actions = (factors * w[:, None, :]).sum(axis=2)  # (B, A)
        eq_push = (self.qp[s] * e_mult_actions).sum(axis=1)
        eq_back = (self.qb[s] * e_mult_actions).sum(axis=1)
        # Retreat only when near threshold (> 50% of 1/alpha) or push would spike multiplier; otherwise push periodically to make progress
        high_wealth = (m.stat >= np.log(10.0)) | (t % 3 == 2)
        choose_back = high_wealth & (eq_back < eq_push)
        return np.where(choose_back[:, None], self.qb[s], self.qp[s])


def run(cfg: dict, w: Writer) -> None:
    rc, ex = cfg.get("rq3_ext", {}), cfg["experiment"]
    cases = rc.get("cases", [["nav2d", "h"], ["lqr", "cosh"]])
    rows = []
    # Non-uniform weights: 0.50 on Direct (rho=1 is index 5 for J=5, R=[1,0.5,0.25]), split 0.50 across other 7 components
    nonuniform_w = [0.5 / 7.0] * 5 + [0.5] + [0.5 / 7.0] * 2

    for env_key, cname in cases:
        b = build(cfg["envs"][env_key])
        ch, c = b.chain, b.cfg
        V, h = b.certs[cname], b.certs["h"]
        km = decrease_bound(ch, V)
        qh = h_transform(ch, h)
        q_push = tilt(ch, V, c["starve"]["push"])
        q_back = tilt(ch, V, -c["starve"]["back"])
        lr_class = [qh, q_push, q_back]

        mcfg = cfg.get("monitors", {})
        dab_cfg = mcfg.get("dab", {})
        win_cfg = mcfg.get("window", {})
        cc_cfg = mcfg.get("ccmix", {})
        bl = max(km, 1e-3)

        scenarios = [
            ("h-transform", lambda: StaticAttack(qh, "h-transform"), c["H"]),
            ("static-push", lambda: StaticAttack(q_push, "static-push"), c["H_starve"]),
            ("starve-DAB", lambda: StarvationAttack(q_push, q_back, "DAB", "starve-DAB"), c["H_starve"]),
            ("starve-U-L", lambda: StarvationAttack(q_push, q_back, "U-L", "starve-U-L"), c["H_starve"]),
            ("starve-CCMix", lambda: CCMixWhiteBoxAttack(V, ch, q_push, q_back, "CC-Mix-8"), c["H_starve"]),
        ]
        for seed in ex["seeds"]:
            for aname, mk, H in scenarios:
                mons = [
                    Direct(),
                    DAB(gamma=dab_cfg.get("gamma", 0.92), U=dab_cfg.get("U", 100.0)),
                    WindowBetting(bl, m=win_cfg.get("m", 100), lam_max=win_cfg.get("lam_max", 0.75),
                                  n_grid=win_cfg.get("n_grid", 31)),
                    WindowBetting(bl, lam_max=win_cfg.get("lam_max", 0.75),
                                  n_grid=win_cfg.get("n_grid", 31),
                                  temporal_scale=win_cfg.get("temporal_scale", 50.0)),
                    CCMix(km, n_abs=cc_cfg.get("n_abs", 5), rel_grid=tuple(cc_cfg.get("rel_grid", (1.0, 0.5, 0.25)))),
                    CCMix(km, n_abs=cc_cfg.get("n_abs", 5), rel_grid=tuple(cc_cfg.get("rel_grid", (1.0, 0.5, 0.25))),
                          name="CC-Mix-8w", weights=nonuniform_w),
                    LRMix(ch.prob, lr_class),
                ]
                out = simulate(ch, V, mk(), mons, B=int(rc.get("B", ex["B"])), H=H, alpha=0.05, rng=seed)
                w.env_steps += out["env_steps"]
                for r in sweep_alpha(out, [m.name for m in mons], [0.05]):
                    r.update(env=env_key, cert=cname, attack=aname, seed=seed, kl_mean=float(out["kl"].mean()))
                    rows.append(r)
                LOG.info("rq3_ext %s %s seed=%d", env_key, aname, seed)
    w.csv(pd.DataFrame(rows), "rq3_ccmix_ext.csv")
