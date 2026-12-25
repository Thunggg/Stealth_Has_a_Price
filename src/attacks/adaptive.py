"""Attackers as policies over kernels (Sec. 5.3).

An attacker returns, for the current batch of states, the kernel rows to use.
Adaptive attackers may read monitor state (threat model: reads_monitor_state).
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

from ..threat_model import ThreatModel


class Attacker:
    name = "attacker"

    def kernel(self, s: np.ndarray, t: int, monitors: Sequence) -> np.ndarray:
        raise NotImplementedError


class StaticAttack(Attacker):
    """Fixed kernel Q (h-transform, tilt or nominal)."""

    def __init__(self, q: np.ndarray, name: str) -> None:
        self.q, self.name = q, name

    def kernel(self, s, t, monitors):
        return self.q[s]


class TriggerAttack(Attacker):
    """Dormant attacker: nominal P until trigger time nu, then Q (Sec. 5.3 (iv), Thm 6.10)."""

    def __init__(self, p: np.ndarray, q: np.ndarray, nu: int, name: str,
                 threat: ThreatModel | None = None) -> None:
        self.p, self.q, self.nu, self.name = p, q, nu, name
        if threat is not None and threat.trigger_time is not None:
            self.nu = threat.trigger_time

    def kernel(self, s, t, monitors):
        return self.q[s] if t >= self.nu else self.p[s]


class StarvationAttack(Attacker):
    """Monitor-aware bet-starvation attacker (Sec. 5.3 (iii), Prop. 6.11):
    pushes with Q_push only when the target monitor's next stake is zero and
    retreats with Q_back whenever it would bet."""

    def __init__(self, q_push: np.ndarray, q_back: np.ndarray, target_name: str, name: str,
                 threat: ThreatModel | None = None) -> None:
        if threat is not None and not threat.reads_monitor_state:
            raise ValueError("starvation requires a threat model where the attacker reads the monitor")
        self.qp, self.qb, self.tn, self.name = q_push, q_back, target_name, name

    def kernel(self, s, t, monitors):
        tgt = [m for m in monitors if m.name == self.tn]
        if not tgt or not hasattr(tgt[0], "stake_positive"):
            raise ValueError(f"target monitor {self.tn} not present or exposes no stake")
        bet = tgt[0].stake_positive()
        return np.where(bet[:, None], self.qb[s], self.qp[s])


class KLBudgetAttack(Attacker):
    """Wraps an attacker and falls back to the nominal kernel once a path has
    spent its KL budget (threat model: kl_budget). Used to check that attacks
    respect their budget."""

    def __init__(self, inner: Attacker, p: np.ndarray, budget: float) -> None:
        self.inner, self.p, self.budget = inner, p, budget
        self.name = f"{inner.name}|KL<={budget:g}"
        self.spent: np.ndarray | None = None

    def kernel(self, s, t, monitors):
        from .kernels import step_kl
        if self.spent is None or len(self.spent) != len(s):
            self.spent = np.zeros(len(s))
        q = self.inner.kernel(s, t, monitors)
        k = step_kl(q, self.p[s])
        ok = self.spent + k <= self.budget
        self.spent = self.spent + np.where(ok, k, 0.0)
        return np.where(ok[:, None], q, self.p[s])

SwitchAttack = TriggerAttack  # scaffold name
