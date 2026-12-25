"""Trivial reference monitors used in tests and as sanity floors."""
from __future__ import annotations

import numpy as np

from ..methods.monitors import Monitor


class NeverAlarm(Monitor):
    name = "never"

    def reset(self, B, V0):
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        pass


class RandomAlarm(Monitor):
    """Alarms at each active step independently with probability p (not an
    e-process; a sanity floor for metric code)."""

    def __init__(self, p: float, seed: int = 0) -> None:
        self.p, self.rng = p, np.random.default_rng(seed)
        self.name = f"random(p={p:g})"

    def reset(self, B, V0):
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        fire = active & (self.rng.random(len(Vp)) < self.p)
        self.stat = np.where(fire, np.inf, self.stat)
