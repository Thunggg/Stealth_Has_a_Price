"""Algorithm 1: stealth budget map and cheapest attack (Sec. 5.1)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..attacks.kernels import h_transform
from ..envs.chains import Chain
from .certificates import hitting_probability


@dataclass
class StealthBudget:
    beta_V: np.ndarray                 # log(1/V(x)), model-free lower bound (line 1)
    h: np.ndarray | None = None        # hitting probability (line 3)
    beta_h: np.ndarray | None = None   # log(1/h(x)), exact minimum (line 4)
    P_h: np.ndarray | None = None      # cheapest attack kernel (line 5, Eq. 1)


def log_inverse(v: np.ndarray) -> np.ndarray:
    """log(1/v) in nats, +inf where v == 0."""
    with np.errstate(divide="ignore"):
        return np.where(v > 0, -np.log(np.where(v > 0, v, 1.0)), np.inf)


def stealth_budget_map(V: np.ndarray, chain: Chain | None = None) -> StealthBudget:
    """Alg. 1. Line 1: beta_V = log(1/V). Lines 2-5 (if the kernel is known):
    solve for h, beta_h = log(1/h) >= beta_V (Thm 6.2 + Lemma 6.1), and the
    h-transform kernel P^h."""
    out = StealthBudget(beta_V=log_inverse(V))                 # line 1
    if chain is not None:                                       # line 2
        h = hitting_probability(chain)                          # line 3
        out.h = h
        out.beta_h = log_inverse(h)                             # line 4
        out.P_h = h_transform(chain, h)                         # line 5
    return out                                                  # line 7
