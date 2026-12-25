"""Simplified single-account log-return betting of Giacobbe et al. (2026),
their Eq. 5. Scores W_i = D_i / B_loss with B_loss a known loss bound
(= kappa_-). U-L: uniform weights over the last m scores. T-L: exponential
temporal weights with scale r. The stake maximises the weighted historical
log return over a grid of lambda in [0, lam_max].
Draft defaults: m = 100, r = 50, lam_max = 0.75, 31 grid points.
The spatial S-L variant is not implemented (see external_wrappers)."""
from __future__ import annotations

import numpy as np

from .base import BettingBaseline


class WindowBetting(BettingBaseline):
    def __init__(self, B_loss: float, m: int = 100, lam_max: float = 0.75,
                 temporal_scale: float | None = None, n_grid: int = 31) -> None:
        self.Bl, self.m, self.lmax = B_loss, m, lam_max
        self.r = temporal_scale
        self.grid = np.linspace(0, lam_max, n_grid)
        self.name = "T-L" if temporal_scale else "U-L"

    def reset(self, B, V0):
        self.buf = np.zeros((B, self.m))
        self.obj = np.zeros((B, len(self.grid)))
        self.lam = np.zeros(B)
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        W = np.clip((Vn - Vp) / self.Bl, -1.0, None)
        f = np.maximum(1.0 + self.lam * W, 1e-300)
        self.stat = np.where(active, self.stat + np.log(f), self.stat)
        new = np.log1p(self.grid[None] * W[:, None])
        if self.r is None:
            old = np.log1p(self.grid[None] * self.buf[:, :1])
            obj = self.obj + new - old
            buf = np.concatenate([self.buf[:, 1:], W[:, None]], 1)
            self.buf = np.where(active[:, None], buf, self.buf)
        else:
            obj = np.exp(-1.0 / self.r) * self.obj + new
        self.obj = np.where(active[:, None], obj, self.obj)
        best = self.grid[np.argmax(self.obj, 1)]
        self.lam = np.where(active, best, self.lam)


def UL(B_loss: float, m: int = 100, lam_max: float = 0.75, n_grid: int = 31) -> WindowBetting:
    return WindowBetting(B_loss, m=m, lam_max=lam_max, n_grid=n_grid)


def TL(B_loss: float, temporal_scale: float = 50.0, lam_max: float = 0.75, n_grid: int = 31) -> WindowBetting:
    return WindowBetting(B_loss, lam_max=lam_max, temporal_scale=temporal_scale, n_grid=n_grid)
