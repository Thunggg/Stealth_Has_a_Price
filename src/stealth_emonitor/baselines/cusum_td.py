"""CUSUM-TD runtime monitor (CUSUM on critic temporal-difference errors)."""
from __future__ import annotations

from typing import Any

import numpy as np

from ..methods.monitors import LOG_FLOOR, Monitor


class CUSUMTD(Monitor):
    """CUSUM detector on temporal-difference (TD) errors ``|r + gamma V(s') - V(s)|``.

    Calibrated on clean held-out rollouts so that false alarms stay <= ``alpha``.
    At runtime, ``info`` may pass a dict with ``"td_error"`` (shape ``(B,)``).
    """

    def __init__(
        self,
        td_mean: float = 0.0,
        td_std: float = 1.0,
        drift_k: float = 0.5,
        threshold_offset: float = 0.0,
        name: str = "CUSUM-TD",
    ) -> None:
        self.td_mean = float(td_mean)
        self.td_std = float(max(td_std, 1e-6))
        self.drift_k = float(drift_k)
        self.threshold_offset = float(threshold_offset)
        self.name = name

    @classmethod
    def fit(
        cls,
        clean_td_errors: np.ndarray,
        alpha: float = 0.05,
        drift_k: float = 0.5,
    ) -> "CUSUMTD":
        """Fit normalization and calibrate threshold offset on clean TD-error rollouts.

        ``clean_td_errors`` has shape ``(N, T)``.
        """
        arr = np.abs(np.asarray(clean_td_errors, dtype=float))
        if arr.ndim == 1:
            arr = arr[:, None]
        mean = float(arr.mean())
        std = float(max(arr.std(), 1e-6))
        z = (arr - mean) / std

        N, T = z.shape
        cusum = np.zeros(N, dtype=float)
        max_c = np.zeros(N, dtype=float)
        for t in range(T):
            cusum = np.maximum(0.0, cusum + z[:, t] - drift_k)
            max_c = np.maximum(max_c, cusum)
        q = float(np.quantile(max_c, max(0.0, 1.0 - alpha)))
        offset = float(np.log(1.0 / alpha)) - max(q, 1e-6)
        return cls(td_mean=mean, td_std=std, drift_k=drift_k, threshold_offset=offset)

    def reset(self, B: int, V0: np.ndarray) -> None:
        self.cusum = np.zeros(B, dtype=float)
        self.stat = np.full(B, LOG_FLOOR, dtype=float)

    def update(self, Vp: np.ndarray, Vn: np.ndarray, active: np.ndarray, info: Any = None) -> None:
        if isinstance(info, dict) and "td_error" in info:
            td = np.abs(np.asarray(info["td_error"], dtype=float))
        else:
            td = np.abs(Vn - Vp)
        z = (td - self.td_mean) / self.td_std
        nxt = np.maximum(0.0, self.cusum + z - self.drift_k)
        self.cusum = np.where(active, nxt, self.cusum)
        self.stat = np.where(active, self.cusum + self.threshold_offset, self.stat)
