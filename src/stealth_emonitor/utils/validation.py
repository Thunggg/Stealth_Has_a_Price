"""Input validation helpers."""
from __future__ import annotations

import numpy as np


def check_kernel(nxt: np.ndarray, prob: np.ndarray, tol: float = 1e-9) -> None:
    """A successor table is valid if shapes agree, probabilities are in [0,1]
    and rows sum to one."""
    if nxt.shape != prob.shape:
        raise ValueError("nxt and prob must have the same shape")
    if (prob < -tol).any() or (prob > 1 + tol).any():
        raise ValueError("probabilities outside [0,1]")
    if np.max(np.abs(prob.sum(1) - 1.0)) > 1e-8:
        raise ValueError("rows of the kernel must sum to one")


def check_alpha(alpha: float) -> None:
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie in (0,1)")
