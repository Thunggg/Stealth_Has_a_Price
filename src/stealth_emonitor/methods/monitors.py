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


def logmeanexp(x: np.ndarray, axis: int = 1, log_weights: np.ndarray | None = None) -> np.ndarray:
    if log_weights is not None:
        xw = x + log_weights[None, :]
        mx = xw.max(axis)
        return mx + np.log(np.sum(np.exp(xw - np.expand_dims(mx, axis)), axis))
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
                 n_grid: int | None = None, weights: Sequence[float] | None = None) -> None:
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
        if weights is not None:
            w = np.asarray(weights, float)
            if w.shape != (self.G,) or np.any(w <= 0):
                raise ValueError(f"weights must have length {self.G} and be > 0")
            self.log_weights = np.log(w / w.sum())
        else:
            self.log_weights = None
        self.name = name or f"CC-Mix-{self.G}"

    def reset(self, B, V0):
        self.logw = np.zeros((B, self.G))
        self.stat = np.zeros(B)
        self.qv = np.zeros(B)
        self.flagged = np.zeros(B, bool)

    def update(self, Vp, Vn, active, info=None):
        d = Vn - Vp                                                     # line 1
        zero_pos = (len(self.rhos) > 0) & (Vp <= 0.0) & (d > 0.0)       # line 6 V=0, D>0 -> ALARM
        violated = active & ((d < -self.km - 1e-12) | zero_pos)         # line 2 + line 6 guard
        rel_lam = np.where(Vp[:, None] > 0.0,
                           self.rhos[None] / np.maximum(Vp, 1e-12)[:, None], 0.0)
        lam = np.concatenate([np.broadcast_to(self.lams, (len(Vp), len(self.lams))), rel_lam], 1)
        f = np.maximum(1.0 + lam * d[:, None], _TINY)                    # lines 3-4
        self.logw = np.where(active[:, None], self.logw + np.log(f), self.logw)
        s = logmeanexp(self.logw, log_weights=self.log_weights)           # line 5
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


def tv_tempering_kappa(
    nominal_prob: np.ndarray,
    attack_probs: Sequence[np.ndarray],
    delta: float,
    true_prob: np.ndarray | None = None,
) -> np.ndarray:
    """Per-kernel, per-state tempering offset kappa_k(s) for delta-misspecification.

    If ``true_prob`` is given, uses the exact log MGF offset
      kappa_k(s) = max(0, log sum_y P_true(s, y) * Q_k(s, y) / P_hat(s, y)).
    Otherwise uses the conservative TV-ball upper bound for ||P_true(s,.) - P_hat(s,.)||_TV <= delta:
      kappa_k(s) = log(1 + delta * (max_y r_k(s, y) - min_y r_k(s, y)))
    where r_k(s, y) = Q_k(s, y) / P_hat(s, y) over support P_hat(s, y) > 0.
    """
    K = len(attack_probs)
    S = nominal_prob.shape[0]
    kappa = np.zeros((K, S), dtype=float)
    p_safe = np.maximum(nominal_prob, _TINY)
    for k, q in enumerate(attack_probs):
        ratio = np.where(nominal_prob > 0.0, q / p_safe, 1.0)
        if true_prob is not None:
            mgf = (true_prob * ratio).sum(axis=1)
            kappa[k] = np.maximum(0.0, np.log(np.maximum(mgf, 1.0)))
        elif delta > 0.0:
            span = np.maximum(ratio.max(axis=1) - ratio.min(axis=1), 0.0)
            kappa[k] = np.log1p(delta * span)
    return kappa


class TemperedLRMix(Monitor):
    """Tempered LR-Mix for misspecified nominal kernels (P2-1).

    Subtracts per-step tempering offset kappa_k(s) from each log-likelihood ratio:
      log L_k(t) = sum_{s=1}^t (log(Q_k(x_{s-1}, x_s) / P_hat(x_{s-1}, x_s)) - kappa_k(x_{s-1}))
    so that exp(log L_k(t)) remains a supermartingale under any P_true within
    the misspecification set, keeping false-alarm rate <= alpha.
    """

    def __init__(
        self,
        nominal_prob: np.ndarray,
        attack_probs: Sequence[np.ndarray],
        kappa_step: np.ndarray | float = 0.0,
        name: str | None = None,
    ) -> None:
        if len(attack_probs) == 0:
            raise ValueError("TemperedLRMix needs at least one attack kernel")
        self.p = nominal_prob
        self.qs = list(attack_probs)
        K, S = len(self.qs), nominal_prob.shape[0]
        arr = np.asarray(kappa_step, dtype=float)
        if arr.ndim == 0:
            self.kappa = np.full((K, S), float(arr))
        elif arr.ndim == 1:
            self.kappa = np.broadcast_to(arr[None, :], (K, S)).copy()
        else:
            self.kappa = arr
        self.name = name or f"TemperedLR-mix(K={K})"

    def reset(self, B: int, V0: np.ndarray) -> None:
        self.logL = np.zeros((B, len(self.qs)))
        self.stat = np.zeros(B)

    def update(self, Vp: np.ndarray, Vn: np.ndarray, active: np.ndarray, info: Any = None) -> None:
        s, m = info
        lp = np.log(np.maximum(self.p[s, m], _TINY))
        for k, q in enumerate(self.qs):
            r = np.log(np.maximum(q[s, m], _TINY)) - lp - self.kappa[k, s]
            self.logL[:, k] = np.where(active, self.logL[:, k] + r, self.logL[:, k])
        self.stat = np.where(active, logmeanexp(self.logL), self.stat)


class RatioPAC(Monitor):
    """PAC-calibrated certificate-ratio e-monitor: M_t = prod V(x_s) / (V(x_{s-1}) + eta_pac)."""

    def __init__(self, eta_pac: float = 0.0, name: str | None = None) -> None:
        self.eta_pac = float(max(eta_pac, 0.0))
        self.name = name or "Ratio-PAC"

    def reset(self, B: int, V0: np.ndarray) -> None:
        self.stat = np.zeros(B)

    def update(self, Vp: np.ndarray, Vn: np.ndarray, active: np.ndarray, info: Any = None) -> None:
        denom = np.maximum(Vp + self.eta_pac, 1e-12)
        ratio = np.maximum(Vn / denom, _TINY)
        self.stat = np.where(active, self.stat + np.log(ratio), self.stat)


class RatioCUSUM(Monitor):
    """Resetting CUSUM variant of Ratio-PAC: log C_t = max(0, log C_{t-1}) + log(V_n / (V_p + eta_pac))."""

    def __init__(self, eta_pac: float = 0.0, n_cal: int = 1, name: str | None = None) -> None:
        self.eta_pac = float(max(eta_pac, 0.0))
        self.ncal = max(int(n_cal), 1)
        self.name = name or "Ratio-CUSUM"

    def reset(self, B: int, V0: np.ndarray) -> None:
        self.logC = np.zeros(B)
        self.stat = np.full(B, LOG_FLOOR)

    def update(self, Vp: np.ndarray, Vn: np.ndarray, active: np.ndarray, info: Any = None) -> None:
        denom = np.maximum(Vp + self.eta_pac, 1e-12)
        lr = np.log(np.maximum(Vn / denom, _TINY))
        nxt = np.maximum(self.logC, 0.0) + lr
        self.logC = np.where(active, nxt, self.logC)
        s = self.logC - np.log(self.ncal)
        self.stat = np.where(active, s, self.stat)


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
