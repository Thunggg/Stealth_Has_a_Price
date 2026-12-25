"""Data-driven adaptive betting (DAB) of Cao et al. (2026), their Eq. 4:
S_t = g S_{t-1} + d_t,  Q_t = g Q_{t-1} + d_t^2,
lambda_t = min(max(S_t/(Q_t + eps), 0), U, 1/V(x_t)).
Defaults g = 0.92, U = 100 as in the draft (Sec. 7.1)."""
from __future__ import annotations

import numpy as np

from .base import BettingBaseline


class DAB(BettingBaseline):
    name = "DAB"

    def __init__(self, gamma: float = 0.92, U: float = 100.0) -> None:
        if not 0 < gamma <= 1:
            raise ValueError("gamma must be in (0, 1]")
        self.g, self.U = gamma, U

    def reset(self, B, V0):
        self.S = np.zeros(B)
        self.Q = np.zeros(B)
        self.lam = np.zeros(B)
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        d = Vn - Vp
        f = np.maximum(1.0 + self.lam * d, 1e-300)
        self.stat = np.where(active, self.stat + np.log(f), self.stat)
        S = self.g * self.S + d
        Q = self.g * self.Q + d * d
        self.S = np.where(active, S, self.S)
        self.Q = np.where(active, Q, self.Q)
        lam = np.minimum(np.maximum(self.S / (self.Q + 1e-12), 0.0), self.U)
        lam = np.minimum(lam, 1.0 / np.maximum(Vn, 1e-12))
        self.lam = np.where(active, lam, self.lam)
