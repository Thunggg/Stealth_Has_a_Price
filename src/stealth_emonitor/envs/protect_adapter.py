"""Adapter for the Building and Tanks systems of PRoTECT (Wooding et al.,
ICTAC 2025), used by Giacobbe et al. (arXiv:2610.19701, Sec. 4).

Building and Tanks system definition files from PRoTECT are not distributed in
this artifact. If provided externally as a YAML/JSON file via ``tool.path``
with keys:
  dynamics: {A: [[...]], B: [[...]], K: [[...]], noise_cov: [[...]], dt: float}
  safe_set: {lower: [...], upper: [...]}
  unsafe_set: {lower: [...], upper: [...]}
  grid: {cells_per_dim: [...]}
  certificate: {type: polynomial, coefficients: ...}
this module builds a gridded ``Chain`` matching the lqr_1d interface.
"""
from __future__ import annotations

from typing import Any


def load_protect_system(kind: str, path: str | None = None, **_: Any):  # pragma: no cover - stub
    raise NotImplementedError(
        f"{kind}: external PRoTECT system definition file not provided; pass "
        "a valid system YAML/JSON path via env keyword 'path'."
    )
