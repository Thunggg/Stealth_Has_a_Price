"""BehaviorGuard runtime monitor (CUSUM on action-distribution deviation)."""
from __future__ import annotations

from typing import Any

import numpy as np

from ..methods.monitors import LOG_FLOOR, Monitor


class BehaviorGuard(Monitor):
    """CUSUM detector on action deviation relative to a clean reference baseline.

    During calibration on clean rollouts, ``fit_baseline(actions)`` records
    per-dimension mean/std and sets the drift ``k`` and alarm offset so that
    false alarms stay <= ``alpha`` on held-out clean episodes.
    At runtime, ``info`` may pass ``action`` (np.ndarray of shape ``(B, D)``)
    or a dict containing ``"action"`` (and optionally ``"ref_action"``).
    """

    def __init__(
        self,
        ref_mean: np.ndarray | float = 0.0,
        ref_std: np.ndarray | float = 1.0,
        drift_k: float = 0.5,
        threshold_offset: float = 0.0,
        name: str = "BehaviorGuard",
    ) -> None:
        self.ref_mean = np.asarray(ref_mean, dtype=float)
        self.ref_std = np.maximum(np.asarray(ref_std, dtype=float), 1e-6)
        self.drift_k = float(drift_k)
        self.threshold_offset = float(threshold_offset)
        self.name = name

    @classmethod
    def fit(
        cls,
        clean_actions: np.ndarray,
        alpha: float = 0.05,
        drift_k: float = 0.5,
        ref_actions: np.ndarray | None = None,
    ) -> "BehaviorGuard":
        """Fit reference statistics and calibrate threshold offset on clean rollouts.

        ``clean_actions`` has shape ``(N, T, D)`` or ``(N, D)``.
        """
        arr = np.asarray(clean_actions, dtype=float)
        if arr.ndim == 2:
            arr = arr[:, None, :]
        diff = arr - np.asarray(ref_actions, dtype=float) if ref_actions is not None else arr
        mean = diff.mean(axis=(0, 1)) if ref_actions is None else np.zeros(arr.shape[-1])
        std = np.maximum(arr.std(axis=(0, 1)), 1e-6)

        # Calibrate so that max CUSUM stat on clean episodes stays below log(1/alpha)
        N, T, _ = diff.shape
        z = np.linalg.norm((diff - mean) / std, axis=-1) / np.sqrt(arr.shape[-1])
        cusum = np.zeros(N, dtype=float)
        max_c = np.zeros(N, dtype=float)
        for t in range(T):
            cusum = np.maximum(0.0, cusum + z[:, t] - drift_k)
            max_c = np.maximum(max_c, cusum)
        q = float(np.quantile(max_c, max(0.0, 1.0 - alpha)))
        target = float(np.log(1.0 / alpha))
        offset = target - max(q, 1e-6)
        return cls(ref_mean=mean, ref_std=std, drift_k=drift_k, threshold_offset=offset)

    def reset(self, B: int, V0: np.ndarray) -> None:
        self.cusum = np.zeros(B, dtype=float)
        self.stat = np.full(B, LOG_FLOOR, dtype=float)

    def update(self, Vp: np.ndarray, Vn: np.ndarray, active: np.ndarray, info: Any = None) -> None:
        if isinstance(info, dict) and "action" in info:
            act = np.asarray(info["action"], dtype=float)
            ref = np.asarray(info.get("ref_action", self.ref_mean), dtype=float)
            z = np.linalg.norm((act - ref) / self.ref_std, axis=-1) / np.sqrt(max(act.shape[-1], 1))
        else:
            # Fallback to certificate increment when action is not provided
            z = np.maximum(Vn - Vp, 0.0) / np.maximum(self.ref_std.mean(), 1e-6)
        nxt = np.maximum(0.0, self.cusum + z - self.drift_k)
        self.cusum = np.where(active, nxt, self.cusum)
        self.stat = np.where(active, self.cusum + self.threshold_offset, self.stat)
