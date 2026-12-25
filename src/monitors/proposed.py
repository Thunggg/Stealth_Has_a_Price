"""Proposed CertGuard monitors: Ratio-PAC, Local-T3, Tempered-T2, Ratio-CUSUM, Grid-SR."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from .base import BaseMonitor, logsumexp_rows, to_numpy
from .baselines import BehaviorGuard, CertRatioNaive, DAB_ONS, FixedGridMix, TDCUSUM

_EPS = 1e-12


class RatioPAC(BaseMonitor):
    """Scale-free PAC-calibrated product e-monitor (Theorem 3b).

    Step e-value: m_t^{PAC} = V(x_{t+1}) / (V(x_t) + eta_pac) >= 0.
    Valid under unbounded noise (e.g., Gaussian LQR) without increment clipping.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        eta_pac: float = 0.0,
        threshold: Optional[float] = None,
    ):
        super().__init__(name="Ratio-PAC", alpha=alpha, threshold=threshold)
        self.eta_pac = float(max(0.0, eta_pac))

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        pass

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        eta = float(info.get("eta_pac", self.eta_pac))
        m_t = np.maximum(v_next, 0.0) / np.maximum(v_t + eta, _EPS)
        return self.log_score + np.log(np.maximum(m_t, 1e-300))


class LocalT3(BaseMonitor):
    """Predictable local-scaled additive product e-monitor (Theorem 3a).

    E_t = prod_{s=0}^{t-1} (1 + lambda_s * D_s), where lambda_s = bet_frac / delta(x_s)
    is F_s-measurable and |lambda_s * D_s| <= 0.5.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        bet_frac: float = 0.50,
        eta_pac: float = 0.0,
        global_delta: Optional[float] = None,
        threshold: Optional[float] = None,
    ):
        if not (0.0 < bet_frac <= 0.50):
            raise ValueError(f"bet_frac must be in (0, 0.5], got {bet_frac}")
        super().__init__(name="Local-T3", alpha=alpha, threshold=threshold)
        self.bet_frac = float(bet_frac)
        self.eta_pac = float(max(0.0, eta_pac))
        self.global_delta = None if global_delta is None else float(global_delta)
        self.clip_count: int = 0

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        self.clip_count = 0

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        if "delta_local" in info and info["delta_local"] is not None:
            delta = np.maximum(to_numpy(info["delta_local"], dtype=np.float64), _EPS)
        elif self.global_delta is not None:
            delta = np.full(self.batch_size, max(self.global_delta, _EPS), dtype=np.float64)
        else:
            delta = np.ones(self.batch_size, dtype=np.float64)

        lam = self.bet_frac / delta
        d_s = (v_next - v_t) - self.eta_pac
        raw_u = lam * d_s
        clipped_u = np.clip(raw_u, -0.5, 0.5)
        self.clip_count += int(np.sum(np.abs(raw_u) > 0.5 + 1e-12))
        return self.log_score + np.log1p(clipped_u)


class TemperedT2(BaseMonitor):
    """Misspecification-robust Mixture Likelihood-Ratio monitor (Theorem 2).

    Maintains per-hypothesis log-likelihood ratios in log space and aggregates via
    numerically stable log-mean-exp. Subtracting predictable slack `kappa_{k,t}`
    preserves anytime-valid FPR control under dynamics misspecification.

    Provide transition LRs either via:
      - `info['log_lrs_step']` of shape (B, K) (+ optional `info['kappa_step']`), OR
      - Init matrices `P_hat` and `Q_list` with `info['state_idx']`, `info['next_state_idx']`.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        n_hypotheses: Optional[int] = None,
        P_hat: Optional[np.ndarray] = None,
        Q_list: Optional[Sequence[np.ndarray]] = None,
        default_kappa: float = 0.0,
        threshold: Optional[float] = None,
    ):
        super().__init__(name="Tempered-T2", alpha=alpha, threshold=threshold)
        self.P_hat = None if P_hat is None else np.asarray(P_hat, dtype=np.float64)
        self.Q_list: Optional[List[np.ndarray]] = (
            None if Q_list is None else [np.asarray(Q, dtype=np.float64) for Q in Q_list]
        )
        if self.Q_list is not None:
            self.n_hypotheses = len(self.Q_list)
        elif n_hypotheses is not None:
            self.n_hypotheses = int(n_hypotheses)
        else:
            self.n_hypotheses = 0
        self.default_kappa = float(max(0.0, default_kappa))
        self.log_lrs = np.zeros((0, max(1, self.n_hypotheses)), dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        if "n_hypotheses" in kwargs and kwargs["n_hypotheses"] is not None:
            self.n_hypotheses = int(kwargs["n_hypotheses"])
        k_dim = max(1, self.n_hypotheses)
        self.log_lrs = np.zeros((self.batch_size, k_dim), dtype=np.float64)

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        if "log_lrs_step" in info and info["log_lrs_step"] is not None:
            step_llrs = to_numpy(info["log_lrs_step"], dtype=np.float64)
            if step_llrs.ndim == 1:
                step_llrs = step_llrs[:, None]
            if self.n_hypotheses == 0:
                self.n_hypotheses = step_llrs.shape[1]
                self.log_lrs = np.zeros((self.batch_size, self.n_hypotheses), dtype=np.float64)
        elif self.P_hat is not None and self.Q_list is not None:
            s_idx = to_numpy(info["state_idx"], dtype=np.int64)
            sp_idx = to_numpy(info["next_state_idx"], dtype=np.int64)
            p_vals = np.maximum(self.P_hat[s_idx, sp_idx], 1e-30)
            step_llrs = np.empty((self.batch_size, len(self.Q_list)), dtype=np.float64)
            for k, Q_k in enumerate(self.Q_list):
                q_vals = np.maximum(Q_k[s_idx, sp_idx], 1e-30)
                step_llrs[:, k] = np.log(q_vals) - np.log(p_vals)
        else:
            raise ValueError(
                "TemperedT2 requires either info['log_lrs_step'] or (P_hat, Q_list) with state indices"
            )

        if "kappa_step" in info and info["kappa_step"] is not None:
            kappa = to_numpy(info["kappa_step"], dtype=np.float64)
            if kappa.ndim == 1:
                kappa = kappa[:, None]
        else:
            kappa = self.default_kappa

        self.log_lrs = self.log_lrs + (step_llrs - kappa)
        return logsumexp_rows(self.log_lrs) - math.log(float(self.log_lrs.shape[1]))


class RatioCUSUM(BaseMonitor):
    """Resetting CUSUM e-detector against bet starvation and delayed triggers (Theorem 5).

    Update: C_t = max(1.0, C_{t-1} * m_t^{PAC})  <=>  log C_t = max(0.0, log C_{t-1} + log m_t^{PAC}).
    """

    def __init__(
        self,
        alpha: float = 0.05,
        eta_pac: float = 0.0,
        gamma: Optional[float] = None,
    ):
        thresh = (1.0 / alpha) if gamma is None else float(gamma)
        super().__init__(name="Ratio-CUSUM", alpha=alpha, threshold=thresh)
        self.eta_pac = float(max(0.0, eta_pac))

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        pass

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        if "e_step" in info and info["e_step"] is not None:
            e_t = np.maximum(to_numpy(info["e_step"], dtype=np.float64), 0.0)
        else:
            eta = float(info.get("eta_pac", self.eta_pac))
            e_t = np.maximum(v_next, 0.0) / np.maximum(v_t + eta, _EPS)
        return np.maximum(0.0, self.log_score + np.log(np.maximum(e_t, 1e-300)))


class GridSR(BaseMonitor):
    """Resetting Fixed-Grid Shiryaev-Roberts e-detector (Theorem 5).

    Update per grid point beta:
        R_0(beta) = 0,   R_t(beta) = (1 + R_{t-1}(beta)) * e_t(beta)
    Aggregate statistic:
        R_bar_t = (1 / |G|) * sum_{beta in G} R_t(beta)
    Computed strictly in log space via logaddexp to prevent overflow.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        betas: Sequence[float] = (0.05, 0.10, 0.20, 0.35, 0.50),
        eta_pac: float = 0.0,
        horizon: int = 260,
        gamma: Optional[float] = None,
    ):
        thresh = (float(horizon) / alpha) if gamma is None else float(gamma)
        super().__init__(name="Grid-SR", alpha=alpha, threshold=thresh)
        self.betas = np.asarray(betas, dtype=np.float64)
        if self.betas.ndim != 1 or self.betas.size == 0:
            raise ValueError("betas must be a non-empty 1D sequence")
        self.eta_pac = float(max(0.0, eta_pac))
        self.log_G = math.log(float(self.betas.size))
        self.log_R = np.full((0, self.betas.size), -np.inf, dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        self.log_R = np.full((self.batch_size, self.betas.size), -np.inf, dtype=np.float64)
        self.log_score = np.full(self.batch_size, -np.inf, dtype=np.float64)

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        if "delta_local" in info and info["delta_local"] is not None:
            delta = np.maximum(to_numpy(info["delta_local"], dtype=np.float64), _EPS)
            z = np.clip((v_next - v_t - self.eta_pac) / delta, -1.0, 1.0)
        else:
            m_t = np.maximum(v_next, 0.0) / np.maximum(v_t + self.eta_pac, _EPS)
            z = m_t - 1.0

        mult = np.maximum(1.0 + z[:, None] * self.betas[None, :], _EPS)
        self.log_R = np.logaddexp(0.0, self.log_R) + np.log(mult)
        return logsumexp_rows(self.log_R) - self.log_G


def build_monitor(name: str, alpha: float = 0.05, **kwargs: Any) -> BaseMonitor:
    """Factory constructing any baseline or proposed monitor by config name."""
    registry = {
        "CertRatio-Naive": CertRatioNaive,
        "DAB-ONS": DAB_ONS,
        "FixedGrid-Mix": FixedGridMix,
        "TD-CUSUM": TDCUSUM,
        "BehaviorGuard": BehaviorGuard,
        "Ratio-PAC": RatioPAC,
        "Local-T3": LocalT3,
        "Tempered-T2": TemperedT2,
        "Ratio-CUSUM": RatioCUSUM,
        "Grid-SR": GridSR,
    }
    if name not in registry:
        raise ValueError(f"Unknown monitor '{name}'. Available: {list(registry.keys())}")
    return registry[name](alpha=alpha, **kwargs)
