"""Direct barrier monitor of Cao et al. (2026): M_t = V(x_t)/V(x_0).
Equivalent to the product e-process with lambda_t = 1/V(x_{t-1})."""
from __future__ import annotations

import numpy as np

from ..methods.monitors import Monitor


class Direct(Monitor):
    name = "Direct"

    def reset(self, B, V0):
        self.V0 = np.maximum(V0, 1e-300)
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        s = np.log(np.maximum(Vn, 1e-300) / self.V0)
        self.stat = np.where(active, s, self.stat)
