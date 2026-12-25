"""Certificate-calibrated e-monitors (Sec. 5.2).

All monitors are vectorised over B parallel trajectories and expose
  reset(B, V0), update(Vp, Vn, active, info), stat
where ``stat`` is the log of the evidence process. A level-alpha monitor
alarms when stat >= log(1/alpha) (Def. 4.2, Ville's inequality).
e-detectors (SR/CUSUM) alarm at stat >= log(1/alpha) with stat = log R_t - log n_cal,
i.e. R_t >= n_cal/alpha (Thm 6.10(a)).
"""
from __future__ import annotations

from typing import Any, Sequence

import numpy as np

_TINY = 1e-300
LOG_FLOOR = -700.0


class Monitor:
    name = "monitor"
    stat: np.ndarray

    def reset(self, B: int, V0: np.ndarray) -> None:
        raise NotImplementedError

    def update(self, Vp: np.ndarray, Vn: np.ndarray, active: np.ndarray, info: Any = None) -> None:
        raise NotImplementedError


def logmeanexp(x: np.ndarray, axis: int = 1) -> np.ndarray:
    mx = x.max(axis)
    return mx + np.log(np.mean(np.exp(x - np.expand_dims(mx, axis)), axis))


class FixedLambda(Monitor):
    """Product e-process prod (1 + lambda D_s), constant lambda (Thm 6.6(a)).
    lambda is capped at 1/(2 kappa_-), the range of the pathwise bound of
    Thm 6.6(a); 1 + lambda D >= 1/2 > 0 then holds under Assumption 2."""

    def __init__(self, lam: float, kappa_minus: float) -> None:
        self.lam = float(min(lam, 0.5 / kappa_minus))
        self.km = kappa_minus
        self.name = f"Fixed(l={self.lam:.3g})"

    def reset(self, B, V0):
        self.stat = np.zeros(B)
        self.qv = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        d = Vn - Vp
        f = np.maximum(1.0 + self.lam * d, _TINY)
        self.stat = np.where(active, self.stat + np.log(f), self.stat)
        self.qv = np.where(active, self.qv + d * d, self.qv)


class CCMix(Monitor):
    """CC-Mix, Algorithm 2 (Sec. 5.2, Eqs. 2-3).

    Uniform mixture over a fixed grid G of non-adaptive bets:
      absolute  lambda_j = kappa_-^{-1} 2^{-j}, j = 0..J-1     (Eq. 2)
      relative  lambda_s = rho / V(x_{s-1}), rho in R          (Eq. 3; rho=1 is Direct)
    Draft defaults J = 5, R = {1, 1/2, 1/4}, |G| = 8.
    Line 2 of Alg. 2: an observed decrease below -kappa_- raises an alarm
    (stat = +inf), since it is impossible under Assumption 2."""

    def __init__(self, kappa_minus: float, n_abs: int = 5,
                 rel_grid: Sequence[float] = (1.0, 0.5, 0.25), name: str | None = None,
                 n_grid: int | None = None) -> None:
        if n_grid is not None:   # ablation helper (RQ5): total grid size, absolute bets first
            n_rel = min(len(rel_grid), max(0, n_grid - n_abs)) if n_grid > n_abs else 0
            n_abs = n_grid - n_rel
            rel_grid = tuple(rel_grid[:n_rel])
        self.km = kappa_minus
        self.lams = (1.0 / kappa_minus) / 2.0 ** np.arange(n_abs)
        self.rhos = np.asarray(rel_grid, float)
        self.G = len(self.lams) + len(self.rhos)
        if self.G == 0:
            raise ValueError("empty grid")
        self.name = name or f"CC-Mix-{self.G}"

    def reset(self, B, V0):
        self.logw = np.zeros((B, self.G))
        self.stat = np.zeros(B)
        self.qv = np.zeros(B)
        self.flagged = np.zeros(B, bool)

    def update(self, Vp, Vn, active, info=None):
        d = Vn - Vp                                                     # line 1
        violated = active & (d < -self.km - 1e-12)                       # line 2
        lam = np.concatenate([np.broadcast_to(self.lams, (len(Vp), len(self.lams))),
                              self.rhos[None] / np.maximum(Vp, 1e-12)[:, None]], 1)
        f = np.maximum(1.0 + lam * d[:, None], _TINY)                    # lines 3-4
        self.logw = np.where(active[:, None], self.logw + np.log(f), self.logw)
        s = logmeanexp(self.logw)                                        # line 5
        self.flagged = self.flagged | violated
        s = np.where(self.flagged, np.inf, s)
        self.stat = np.where(active, s, self.stat)
        self.qv = np.where(active, self.qv + d * d, self.qv)


class LRMix(Monitor):
    """LR-Mix (model-based, Sec. 5.2, Thm 6.4): M_t = K^{-1} sum_k L_k(t),
    L_k(t) = prod Q_k(x_{s-1},x_s)/P(x_{s-1},x_s). ``info`` = (s_prev, m_idx)."""

    def __init__(self, nominal_prob: np.ndarray, attack_probs: Sequence[np.ndarray],
                 name: str | None = None) -> None:
        if len(attack_probs) == 0:
            raise ValueError("LR-Mix needs at least one attack kernel")
        self.p = nominal_prob
        self.qs = list(attack_probs)
        self.name = name or f"LR-mix(K={len(self.qs)})"

    def reset(self, B, V0):
        self.logL = np.zeros((B, len(self.qs)))
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        s, m = info
        lp = np.log(np.maximum(self.p[s, m], _TINY))
        for k, q in enumerate(self.qs):
            r = np.log(np.maximum(q[s, m], _TINY)) - lp
            self.logL[:, k] = np.where(active, self.logL[:, k] + r, self.logL[:, k])
        self.stat = np.where(active, logmeanexp(self.logL), self.stat)


class EDetector(Monitor):
    """Shiryaev-Roberts / CUSUM e-detectors (Shin et al. 2024; Sec. 5.2, Thm 6.10)
    over the absolute grid: R_t = (1 + R_{t-1})(1 + l D_t),
    C_t = max(C_{t-1}, 1)(1 + l D_t), averaged over l.
    ``n_cal``: alarm at mean R >= n_cal/alpha gives P(false alarm within n_cal
    steps) <= alpha (Thm 6.10(a)); n_cal = 1 gives ARL >= 1/alpha."""

    def __init__(self, kappa_minus: float, n_grid: int = 8, kind: str = "SR", n_cal: int = 1) -> None:
        if kind not in ("SR", "CUSUM"):
            raise ValueError(kind)
        self.lams = (1.0 / kappa_minus) / 2.0 ** np.arange(n_grid)
        self.kind, self.ncal = kind, n_cal
        self.name = f"e-{kind}"

    def reset(self, B, V0):
        self.R = np.zeros((B, len(self.lams)))
        self.stat = np.full(B, LOG_FLOOR)

    def update(self, Vp, Vn, active, info=None):
        f = np.maximum(1.0 + self.lams[None] * (Vn - Vp)[:, None], 0.0)
        R = (1.0 + self.R) * f if self.kind == "SR" else np.maximum(self.R, 1.0) * f
        self.R = np.where(active[:, None], R, self.R)
        s = np.log(np.maximum(self.R.mean(1), _TINY)) - np.log(self.ncal)
        self.stat = np.where(active, s, self.stat)


# names used by the original scaffold
GridMixture = CCMix
LRMixture = LRMix
SRDetector = EDetector
