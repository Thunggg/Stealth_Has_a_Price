"""Held-out PAC calibration for learned supermartingale certificates."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Optional

import numpy as np
from scipy.stats import beta as beta_dist


def clopper_pearson_ucb(k_violations: int, n: int, delta: float = 0.05) -> float:
    """Exact one-sided Clopper-Pearson upper confidence bound on P(defect > eta)."""
    if n <= 0:
        raise ValueError("n must be positive")
    if k_violations < 0 or k_violations > n:
        raise ValueError(f"k_violations must be in [0, {n}], got {k_violations}")
    if not (0.0 < delta < 1.0):
        raise ValueError(f"delta must be in (0, 1), got {delta}")
    if k_violations == n:
        return 1.0
    return float(beta_dist.ppf(1.0 - delta, k_violations + 1, n - k_violations))


def _finite_sample_order_stat_eta(defects_sorted: np.ndarray, target_q: float, delta: float) -> float:
    """Select smallest sorted defect whose Clopper-Pearson UCB <= (1 - target_q)."""
    n = defects_sorted.size
    allow_prob = 1.0 - target_q
    # defects_sorted is ascending; choosing index idx leaves k = n - 1 - idx strictly above.
    for idx in range(n):
        k = n - 1 - idx
        if clopper_pearson_ucb(k, n, delta=delta) <= allow_prob:
            return float(defects_sorted[idx])
    return float(defects_sorted[-1])


@dataclass
class PACCalibrator:
    """Calibrates the additive supermartingale drift defect eta_pac >= 0.

    Given held-out drift defects d_i = E_P[V(x_{t+1}) | x_i] - V(x_i), finds eta_pac
    so that E_P[V(x_{t+1}) | x_t] <= V(x_t) + eta_pac holds on at least `quantile`
    of calibration states (optionally with finite-sample Clopper-Pearson adjustment).
    """

    quantile: float = 0.99
    delta_conf: float = 0.05
    finite_sample_adj: bool = False
    eta_pac_: Optional[float] = None
    diagnostics_: Optional[Dict[str, Any]] = None

    def fit(self, defects: np.ndarray, extra_defects: Optional[np.ndarray] = None) -> Dict[str, Any]:
        d_main = np.asarray(defects, dtype=np.float64).ravel()
        if d_main.size == 0 or not np.all(np.isfinite(d_main)):
            raise ValueError("defects must be a non-empty finite 1D array")

        def _compute_eta(arr: np.ndarray) -> float:
            if self.finite_sample_adj:
                return _finite_sample_order_stat_eta(np.sort(arr), self.quantile, self.delta_conf)
            return float(np.quantile(arr, self.quantile))

        raw_eta = _compute_eta(d_main)
        if extra_defects is not None:
            d_extra = np.asarray(extra_defects, dtype=np.float64).ravel()
            if d_extra.size > 0 and np.all(np.isfinite(d_extra)):
                raw_eta = max(raw_eta, _compute_eta(d_extra))

        eta_pac = max(0.0, raw_eta)
        n = int(d_main.size)
        k_viol = int(np.sum(d_main > eta_pac))

        self.eta_pac_ = float(eta_pac)
        self.diagnostics_ = {
            "eta_pac": round(self.eta_pac_, 6),
            "quantile": float(self.quantile),
            "delta_conf": float(self.delta_conf),
            "finite_sample_adj": bool(self.finite_sample_adj),
            "n_cal": n,
            "p50_defect": round(float(np.quantile(d_main, 0.50)), 6),
            "p95_defect": round(float(np.quantile(d_main, 0.95)), 6),
            "p99_defect": round(float(np.quantile(d_main, 0.99)), 6),
            "max_defect": round(float(np.max(d_main)), 6),
            "empirical_violation_rate": round(k_viol / n, 6),
            "cp_ucb_violation_rate": round(clopper_pearson_ucb(k_viol, n, self.delta_conf), 6),
        }
        return dict(self.diagnostics_)


def estimate_conditional_drifts(
    obs: np.ndarray,
    diffs: np.ndarray,
    k_neighbors: int = 32,
    max_anchors: int = 2000,
    seed: int = 0,
) -> np.ndarray:
    """Out-of-sample KNN estimator of E_P[V(x_{t+1}) | x_t] - V(x_t).

    Splits ``(obs, diffs)`` into a neighbor pool and held-out anchor states so
    transition noise cancels across local neighbors, preventing raw single-step
    noise from inflating eta_pac.
    """
    from scipy.spatial import cKDTree

    x = np.asarray(obs, dtype=np.float64)
    d = np.asarray(diffs, dtype=np.float64).ravel()
    n = len(d)
    if n < 8:
        return d
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    split = n // 2
    pool_idx, anc_idx = perm[:split], perm[split:]
    if len(anc_idx) > max_anchors:
        anc_idx = anc_idx[:max_anchors]

    scale = np.maximum(x[pool_idx].std(axis=0), 1e-3)
    tree = cKDTree(x[pool_idx] / scale)
    k = min(int(k_neighbors), len(pool_idx))
    _, nn = tree.query(x[anc_idx] / scale, k=k)
    if k == 1:
        nn = nn[:, None]
    return d[pool_idx][nn].mean(axis=1)


def calibrate_lqr_cert(
    env: Any,
    cert: Any,
    rng: np.random.Generator,
    n_cal: int = 1200,
    mc_samples: int = 32,
    quantile: float = 0.99,
    delta_conf: float = 0.05,
    finite_sample_adj: bool = False,
) -> Dict[str, Any]:
    """Run held-out PAC calibration for a learned 2D LQR certificate."""
    ang_c = rng.uniform(0.0, 2.0 * math.pi, size=n_cal)
    rad_c = env.R_U * np.sqrt(rng.uniform(0.0, 1.0, size=n_cal))
    x_cal = np.stack([rad_c * np.cos(ang_c), rad_c * np.sin(ang_c)], axis=1)

    v_cal = cert.value(x_cal)
    x_nxt = env.step_batch(np.repeat(x_cal, mc_samples, axis=0), rng)
    ev_nxt = cert.value(x_nxt).reshape(n_cal, mc_samples).mean(axis=1)
    defects = ev_nxt - v_cal

    calibrator = PACCalibrator(
        quantile=quantile,
        delta_conf=delta_conf,
        finite_sample_adj=finite_sample_adj,
    )
    info = calibrator.fit(defects)

    # Boundary checks
    ang_u = rng.uniform(0.0, 2.0 * math.pi, size=400)
    x_u = np.stack([env.R_U * np.cos(ang_u), env.R_U * np.sin(ang_u)], axis=1)
    min_v_u = float(cert.value(x_u).min())
    v0 = float(cert.value(np.zeros((1, 2), dtype=np.float64))[0])

    info["V_at_origin"] = round(v0, 5)
    info["min_V_on_unsafe"] = round(min_v_u, 5)
    info["is_valid"] = bool(min_v_u >= 0.95 and v0 < 0.25)
    return info
