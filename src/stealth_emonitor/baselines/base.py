"""Common interface for baseline monitors (same as methods.monitors.Monitor)."""
from __future__ import annotations

import numpy as np

from ..methods.monitors import Monitor


class BettingBaseline(Monitor):
    """A monitor whose next stake is predictable and visible to a
    monitor-aware attacker (threat model, Sec. 3). stake_positive() returns
    the (B,) mask of trajectories on which the next bet is non-zero."""
    lam: np.ndarray

    def stake_positive(self) -> np.ndarray:
        return self.lam > 0
