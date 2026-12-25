"""Statistical helpers: bootstrap confidence intervals and paired Wilcoxon test."""

from __future__ import annotations

from typing import Dict, Sequence, Tuple

import numpy as np
from scipy.stats import wilcoxon


def bootstrap_ci(
    values: Sequence[float] | np.ndarray,
    n_resamples: int = 10000,
    ci: float = 0.95,
    seed: int = 0,
) -> Tuple[float, float, float]:
    """Return (mean, low, high) bootstrap confidence interval."""
    arr = np.asarray(values, dtype=np.float64).ravel()
    if arr.size == 0 or not np.all(np.isfinite(arr)):
        raise ValueError("values must be non-empty and finite")
    if not (0.0 < ci < 1.0):
        raise ValueError("ci must be in (0, 1)")

    mean_val = float(np.mean(arr))
    if arr.size == 1:
        return mean_val, mean_val, mean_val

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_resamples, arr.size))
    boot_means = arr[idx].mean(axis=1)
    alpha_tail = 0.5 * (1.0 - ci)
    low = float(np.quantile(boot_means, alpha_tail))
    high = float(np.quantile(boot_means, 1.0 - alpha_tail))
    return mean_val, low, high


def paired_wilcoxon(
    a: Sequence[float] | np.ndarray,
    b: Sequence[float] | np.ndarray,
    alternative: str = "two-sided",
) -> Dict[str, float]:
    """Paired Wilcoxon signed-rank test handling identical vectors cleanly."""
    arr_a = np.asarray(a, dtype=np.float64).ravel()
    arr_b = np.asarray(b, dtype=np.float64).ravel()
    if arr_a.shape != arr_b.shape:
        raise ValueError(f"Shape mismatch: {arr_a.shape} vs {arr_b.shape}")
    diff = arr_a - arr_b
    if np.allclose(diff, 0.0):
        return {"statistic": 0.0, "pvalue": 1.0, "mean_diff": 0.0}
    res = wilcoxon(arr_a, arr_b, alternative=alternative)
    return {
        "statistic": float(res.statistic),
        "pvalue": float(res.pvalue),
        "mean_diff": float(np.mean(diff)),
    }
