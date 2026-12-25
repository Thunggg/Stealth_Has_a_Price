"""Unified vectorized runtime monitor base interface with latency tracking."""

from __future__ import annotations

import math
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np


def to_numpy(arr: Any, dtype: Any = np.float64) -> np.ndarray:
    """Convert numpy array, list, or PyTorch tensor to a numpy array."""
    if arr is None:
        return None  # type: ignore[return-value]
    if hasattr(arr, "detach") and hasattr(arr, "cpu") and hasattr(arr, "numpy"):
        arr = arr.detach().cpu().numpy()
    return np.asarray(arr, dtype=dtype)


def logsumexp_rows(x: np.ndarray) -> np.ndarray:
    """Numerically stable row-wise logsumexp for 2D array (B, K)."""
    m = np.max(x, axis=1, keepdims=True)
    # Guard rows where all entries are -inf (e.g., GridSR at t=0 before update)
    finite_m = np.where(np.isfinite(m), m, 0.0)
    sum_exp = np.sum(np.exp(x - finite_m), axis=1, keepdims=True)
    res = finite_m + np.log(np.maximum(sum_exp, 1e-300))
    return np.where(np.isfinite(m), res, -np.inf).squeeze(1)


@dataclass
class MonitorStepResult:
    alarmed: np.ndarray
    log_score: np.ndarray
    latency_ms: float


class BaseMonitor(ABC):
    """Abstract base class for certificate-calibrated anytime-valid runtime monitors.

    All monitors operate on batched transitions `(x_t, x_next, v_t, v_next, info)`
    and maintain per-trajectory `log_score`, `alarmed_ever`, and `alarm_step`.
    """

    def __init__(self, name: str, alpha: float = 0.05, threshold: Optional[float] = None):
        if not (0.0 < alpha < 1.0):
            raise ValueError(f"alpha must be in (0, 1), got {alpha}")
        self.name = str(name)
        self.alpha = float(alpha)
        self.threshold = float(1.0 / alpha if threshold is None else threshold)
        self.log_threshold = math.log(max(self.threshold, 1e-300))

        self.batch_size: int = 0
        self.step_count: int = 0
        self.log_score: np.ndarray = np.zeros(0, dtype=np.float64)
        self.alarmed_ever: np.ndarray = np.zeros(0, dtype=bool)
        self.alarm_step: np.ndarray = np.full(0, -1, dtype=np.int32)
        self.latencies_ms: List[float] = []

    def reset(self, batch_size: int, v0: Optional[Any] = None, **kwargs: Any) -> None:
        if batch_size <= 0:
            raise ValueError(f"batch_size must be positive, got {batch_size}")
        self.batch_size = int(batch_size)
        self.step_count = 0
        self.log_score = np.zeros(self.batch_size, dtype=np.float64)
        self.alarmed_ever = np.zeros(self.batch_size, dtype=bool)
        self.alarm_step = np.full(self.batch_size, -1, dtype=np.int32)
        self.latencies_ms = []
        self._reset_state(v0=v0, **kwargs)

    @abstractmethod
    def _reset_state(self, v0: Optional[Any] = None, **kwargs: Any) -> None:
        """Reset monitor-specific internal buffers."""

    @abstractmethod
    def _update(
        self,
        x_t: Optional[np.ndarray],
        x_next: Optional[np.ndarray],
        v_t: np.ndarray,
        v_next: np.ndarray,
        info: Dict[str, Any],
    ) -> np.ndarray:
        """Advance monitor by one step and return updated log_score of shape (B,)."""

    def step(
        self,
        x_t: Any,
        x_next: Any,
        v_t: Any,
        v_next: Any,
        info: Optional[Dict[str, Any]] = None,
    ) -> np.ndarray:
        """Advance one batched transition, track latency and first-alarm step."""
        if self.batch_size == 0:
            raise RuntimeError(f"Monitor {self.name} must be reset() before step()")

        x_t_np = None if x_t is None else to_numpy(x_t, dtype=np.float64)
        x_next_np = None if x_next is None else to_numpy(x_next, dtype=np.float64)
        v_t_np = np.atleast_1d(to_numpy(v_t, dtype=np.float64))
        v_next_np = np.atleast_1d(to_numpy(v_next, dtype=np.float64))
        if v_t_np.shape[0] != self.batch_size or v_next_np.shape[0] != self.batch_size:
            raise ValueError(
                f"Expected batch size {self.batch_size}, got v_t={v_t_np.shape}, v_next={v_next_np.shape}"
            )
        info_dict = {} if info is None else info

        t_start = time.perf_counter()
        self.log_score = self._update(x_t_np, x_next_np, v_t_np, v_next_np, info_dict)
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        self.latencies_ms.append(elapsed_ms)

        alarmed_now = self.log_score >= self.log_threshold
        active_mask = info_dict.get("active_mask")
        if active_mask is not None:
            active_np = np.atleast_1d(to_numpy(active_mask, dtype=bool))
            first_hit = (~self.alarmed_ever) & alarmed_now & active_np
        else:
            first_hit = (~self.alarmed_ever) & alarmed_now

        self.alarmed_ever[first_hit] = True
        self.alarm_step[first_hit] = self.step_count
        self.step_count += 1
        return alarmed_now

    def step_with_details(
        self,
        x_t: Any,
        x_next: Any,
        v_t: Any,
        v_next: Any,
        info: Optional[Dict[str, Any]] = None,
    ) -> MonitorStepResult:
        alarmed = self.step(x_t, x_next, v_t, v_next, info=info)
        return MonitorStepResult(
            alarmed=alarmed,
            log_score=self.log_score.copy(),
            latency_ms=self.latencies_ms[-1],
        )

    @property
    def e_values(self) -> np.ndarray:
        return np.exp(np.clip(self.log_score, -700.0, 700.0))

    def latency_summary(self) -> Dict[str, float]:
        if not self.latencies_ms:
            return {"p50_latency_ms": 0.0, "p99_latency_ms": 0.0, "mean_latency_ms": 0.0}
        arr = np.asarray(self.latencies_ms, dtype=np.float64)
        return {
            "p50_latency_ms": float(np.percentile(arr, 50)),
            "p99_latency_ms": float(np.percentile(arr, 99)),
            "mean_latency_ms": float(np.mean(arr)),
        }
