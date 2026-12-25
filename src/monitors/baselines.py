"""Baseline runtime monitors for comparison against CertGuard (ISSTA)."""

from __future__ import annotations

import math
from typing import Any, Dict, Optional, Sequence

import numpy as np

from .base import BaseMonitor, logsumexp_rows, to_numpy

_EPS = 1e-12


class CertRatioNaive(BaseMonitor):
    """Naive certificate-ratio monitor E_t = V(x_t) / V(x_0) (Giacobbe et al. Oct 2026 baseline)."""

    def __init__(self, alpha: float = 0.05, threshold: Optional[float] = None):
        super().__init__(name="CertRatio-Naive", alpha=alpha, threshold=threshold)
        self.v0 = np.ones(0, dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        if v0 is not None:
            v0_arr = np.atleast_1d(to_numpy(v0, dtype=np.float64))
            self.v0 = np.maximum(v0_arr, _EPS).copy()
        else:
            self.v0 = np.full(self.batch_size, -1.0, dtype=np.float64)

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        unset = self.v0 < 0.0
        if np.any(unset):
            self.v0[unset] = np.maximum(v_t[unset], _EPS)
        return np.log(np.maximum(v_next, 1e-300)) - np.log(np.maximum(self.v0, _EPS))


class DAB_ONS(BaseMonitor):
    """Dynamic Adaptive Betting via Online Newton Step (Cao et al. Oct 2026 baseline).

    Supports:
      - Bounded-increment mode when `info['delta_local']` is provided (z in [-1, 1]).
      - Scale-free ratio mode otherwise (m_t = V(x_{t+1})/(V(x_t)+eta_pac), z = m_t - 1).
    """

    def __init__(
        self,
        alpha: float = 0.05,
        eta_pac: float = 0.0,
        beta_max_bounded: float = 0.50,
        beta_max_ratio: float = 0.90,
        threshold: Optional[float] = None,
    ):
        super().__init__(name="DAB-ONS", alpha=alpha, threshold=threshold)
        self.eta_pac = float(eta_pac)
        self.beta_max_bounded = float(beta_max_bounded)
        self.beta_max_ratio = float(beta_max_ratio)
        self.eta_ons = 2.0 / (2.0 - math.log(3.0))
        self.beta = np.zeros(0, dtype=np.float64)
        self.A_ons = np.ones(0, dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        self.beta = np.zeros(self.batch_size, dtype=np.float64)
        self.A_ons = np.ones(self.batch_size, dtype=np.float64)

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
            beta_max = self.beta_max_bounded
        else:
            m_t = np.maximum(v_next, 0.0) / np.maximum(v_t + self.eta_pac, _EPS)
            z = m_t - 1.0
            beta_max = self.beta_max_ratio

        mult = np.maximum(1.0 + self.beta * z, _EPS)
        new_log = self.log_score + np.log(mult)

        g = z / np.maximum(mult, 1e-6)
        self.A_ons = self.A_ons + g * g
        self.beta = np.clip(self.beta + self.eta_ons * g / self.A_ons, 0.0, beta_max)
        return new_log


class FixedGridMix(BaseMonitor):
    """Non-resetting uniform mixture e-process over a fixed grid of betting fractions."""

    def __init__(
        self,
        alpha: float = 0.05,
        betas: Sequence[float] = (0.05, 0.10, 0.20, 0.35, 0.50),
        eta_pac: float = 0.0,
        threshold: Optional[float] = None,
    ):
        super().__init__(name="FixedGrid-Mix", alpha=alpha, threshold=threshold)
        self.betas = np.asarray(betas, dtype=np.float64)
        if self.betas.ndim != 1 or self.betas.size == 0:
            raise ValueError("betas must be a non-empty 1D sequence")
        self.eta_pac = float(eta_pac)
        self.log_G = math.log(float(self.betas.size))
        self.log_wealth = np.zeros((0, self.betas.size), dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        self.log_wealth = np.zeros((self.batch_size, self.betas.size), dtype=np.float64)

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
        self.log_wealth = self.log_wealth + np.log(mult)
        return logsumexp_rows(self.log_wealth) - self.log_G


class TDCUSUM(BaseMonitor):
    """One-sided CUSUM detector on TD error or normalized certificate increment.

    Stores linear CUSUM statistic `S_t` and maps to `log_score` via threshold matching.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        k_drift: float = 0.25,
        h_thresh: float = 5.0,
        default_scale: float = 0.05,
    ):
        super().__init__(name="TD-CUSUM", alpha=alpha, threshold=math.exp(h_thresh))
        self.k_drift = float(k_drift)
        self.h_thresh = float(h_thresh)
        self.default_scale = float(default_scale)
        self.stat = np.zeros(0, dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        self.stat = np.zeros(self.batch_size, dtype=np.float64)

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        if "td_error" in info and info["td_error"] is not None:
            residual = to_numpy(info["td_error"], dtype=np.float64)
        else:
            residual = v_next - v_t

        if "td_scale" in info and info["td_scale"] is not None:
            scale = np.maximum(to_numpy(info["td_scale"], dtype=np.float64), _EPS)
        elif "delta_local" in info and info["delta_local"] is not None:
            scale = np.maximum(to_numpy(info["delta_local"], dtype=np.float64), _EPS)
        else:
            scale = self.default_scale

        z = residual / scale
        self.stat = np.maximum(0.0, self.stat + z - self.k_drift)
        return self.stat.copy()


class BehaviorGuard(BaseMonitor):
    """Certificate-free baseline detecting shift in actions or state displacements.

    Uses nominal reference mean and std to compute a centered standardized deviation
    statistic accumulated with a one-sided CUSUM rule.
    """

    def __init__(
        self,
        alpha: float = 0.05,
        ref_mean: Optional[np.ndarray] = None,
        ref_std: Optional[np.ndarray] = None,
        k_drift: float = 1.25,
        h_thresh: float = 14.0,
    ):
        super().__init__(name="BehaviorGuard", alpha=alpha, threshold=math.exp(h_thresh))
        self.ref_mean = None if ref_mean is None else np.asarray(ref_mean, dtype=np.float64)
        self.ref_std = None if ref_std is None else np.maximum(np.asarray(ref_std, dtype=np.float64), 1e-6)
        self.k_drift = float(k_drift)
        self.h_thresh = float(h_thresh)
        self.stat = np.zeros(0, dtype=np.float64)

    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        if "ref_mean" in kwargs and kwargs["ref_mean"] is not None:
            self.ref_mean = np.asarray(kwargs["ref_mean"], dtype=np.float64)
        if "ref_std" in kwargs and kwargs["ref_std"] is not None:
            self.ref_std = np.maximum(np.asarray(kwargs["ref_std"], dtype=np.float64), 1e-6)
        self.stat = np.zeros(self.batch_size, dtype=np.float64)

    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        if "action" in info and info["action"] is not None:
            feat = to_numpy(info["action"], dtype=np.float64)
        elif x_t is not None and x_next is not None:
            feat = x_next - x_t
        else:
            feat = (v_next - v_t)[:, None]

        if feat.ndim == 1:
            feat = feat[:, None]

        dim = feat.shape[1]
        mean = np.zeros(dim, dtype=np.float64) if self.ref_mean is None else self.ref_mean
        std = np.ones(dim, dtype=np.float64) if self.ref_std is None else self.ref_std
        z_sq = np.mean(((feat - mean) / std) ** 2, axis=1)
        # Centered around nominal E[z^2] = 1
        self.stat = np.maximum(0.0, self.stat + (z_sq - 1.0) - self.k_drift)
        return self.stat.copy()
