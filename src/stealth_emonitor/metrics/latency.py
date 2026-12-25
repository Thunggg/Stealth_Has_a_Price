"""Runtime latency benchmarking for e-monitors and baselines (P2-3).

Measures per-step update latency (p50_ms, p99_ms) in both single-stream
mode (B=1) and vectorised batch mode (B=1000) using ``time.perf_counter()``.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Sequence

import numpy as np
import pandas as pd


def measure_monitor_latency(
    monitor: Any,
    B: int = 1,
    n_steps: int = 500,
    warmup: int = 50,
    seed: int = 0,
    info_fn: Callable[[int], Any] | None = None,
) -> dict[str, float]:
    """Measure per-step ``monitor.update`` latency in milliseconds."""
    rng = np.random.default_rng(seed)
    V0 = rng.uniform(0.01, 0.2, size=B)
    Vp_all = rng.uniform(0.01, 0.5, size=(warmup + n_steps, B))
    Vn_all = np.clip(Vp_all + rng.normal(-0.005, 0.02, size=(warmup + n_steps, B)), 1e-6, 1.0)
    active = np.ones(B, dtype=bool)
    monitor.reset(B, V0)

    times_ms = np.empty(n_steps, dtype=float)
    for t in range(warmup + n_steps):
        info = info_fn(B) if info_fn is not None else None
        t0 = time.perf_counter()
        monitor.update(Vp_all[t], Vn_all[t], active, info)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if t >= warmup:
            times_ms[t - warmup] = dt_ms

    return {
        "monitor": str(getattr(monitor, "name", type(monitor).__name__)),
        "B": int(B),
        "p50_ms": float(np.percentile(times_ms, 50)),
        "p99_ms": float(np.percentile(times_ms, 99)),
        "mean_ms": float(np.mean(times_ms)),
    }


def benchmark_monitors(
    monitors: Sequence[Any],
    batch_sizes: Sequence[int] = (1, 1000),
    n_steps: int = 500,
    info_fn: Callable[[int], Any] | None = None,
) -> pd.DataFrame:
    """Benchmark a sequence of monitors across batch sizes and return a DataFrame."""
    rows = []
    for m in monitors:
        for B in batch_sizes:
            rows.append(measure_monitor_latency(m, B=B, n_steps=n_steps, info_fn=info_fn))
    return pd.DataFrame(rows)
