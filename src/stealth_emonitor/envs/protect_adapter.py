"""Adapter for the Building and Tanks systems of PRoTECT (Wooding et al.,
ICTAC 2025), used by Giacobbe et al. (arXiv:2610.19701, Sec. 4).

The draft lists these benchmarks as planned (Table 6). Their exact dynamics,
noise and certificates are not in the draft, so they are NOT implemented here.
Expected input (docs/data_format.md): a YAML/JSON file at
``tool.path`` with keys
  dynamics: {A: [[...]], B: [[...]], K: [[...]], noise_cov: [[...]], dt: float}
  safe_set: {lower: [...], upper: [...]}
  unsafe_set: {lower: [...], upper: [...]}
  grid: {cells_per_dim: [...]}
  certificate: {type: polynomial, coefficients: ...}
From this file a gridded ``Chain`` with the same interface as lqr_1d can be
built (same Gaussian-weight discretisation, one axis per state dimension).
"""
from __future__ import annotations

from typing import Any


def load_protect_system(kind: str, path: str | None = None, **_: Any):  # pragma: no cover - stub
    raise NotImplementedError(
        f"{kind}: PRoTECT system definition not available. Provide the file "
        "described in docs/data_format.md via env kw 'path' (TODO_IMPLEMENTATION.md)."
    )
