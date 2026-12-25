"""B1 exact discrete MDP environments: 1D Stochastic Chain and 2D Gridworld."""

from __future__ import annotations

from typing import Optional

import numpy as np

from src.certs.exact_hitting import (
    apply_certificate_slack,
    build_doob_h_transform,
    solve_hitting_probability,
)


def sample_categorical_batch(
    P: np.ndarray,
    states: np.ndarray,
    rng: np.random.Generator,
) -> np.ndarray:
    """Vectorized transition sampling from row-stochastic matrix P."""
    cdf = np.cumsum(P[states], axis=1)
    cdf[:, -1] = 1.0
    u = rng.random(size=(states.shape[0], 1))
    return (u > cdf).sum(axis=1).astype(np.int64)


class ChainEnv:
    """1D stochastic control chain on states {0, 1, ..., S}.

    - State 0: safe absorbing set G (h(0) = 0)
    - State S: unsafe absorbing set U (h(S) = 1)
    """

    def __init__(self, S: int = 40, p_plus: float = 0.45, p_minus: float = 0.45, name: str = "chain"):
        if S < 3:
            raise ValueError("S must be >= 3")
        if p_plus <= 0 or p_minus <= 0 or p_plus + p_minus > 1.0 + 1e-12:
            raise ValueError("Invalid transition probabilities")

        self.S = int(S)
        self.n_states = self.S + 1
        self.p_plus = float(p_plus)
        self.p_minus = float(p_minus)
        self.p_stay = max(0.0, 1.0 - self.p_plus - self.p_minus)
        self.name = name

        P = np.zeros((self.n_states, self.n_states), dtype=np.float64)
        P[0, 0] = 1.0
        P[self.S, self.S] = 1.0
        for s in range(1, self.S):
            P[s, s - 1] = self.p_minus
            P[s, s] = self.p_stay
            P[s, s + 1] = self.p_plus
        self.P = P

        self.safe_mask = np.zeros(self.n_states, dtype=bool)
        self.safe_mask[0] = True
        self.unsafe_mask = np.zeros(self.n_states, dtype=bool)
        self.unsafe_mask[self.S] = True

        self.h = solve_hitting_probability(self.P, self.safe_mask, self.unsafe_mask)
        self.Q_h = build_doob_h_transform(self.P, self.h, self.safe_mask, self.unsafe_mask)

    def make_loose_certificate(self, slack: float = 0.05) -> np.ndarray:
        return apply_certificate_slack(self.h, slack, self.safe_mask, self.unsafe_mask)

    def make_tilted_attack(self, boost: float) -> np.ndarray:
        Q = np.zeros_like(self.P)
        Q[0, 0] = 1.0
        Q[self.S, self.S] = 1.0
        p_plus = min(0.95, self.p_plus + boost)
        rem = 1.0 - p_plus
        ratio_m = self.p_minus / (self.p_minus + self.p_stay + 1e-12)
        p_minus = rem * ratio_m
        p_stay = rem - p_minus
        for s in range(1, self.S):
            Q[s, s - 1] = p_minus
            Q[s, s] = p_stay
            Q[s, s + 1] = p_plus
        return Q

    def make_illusory_attack(self, boost: float = 0.12, safe_zone_frac: float = 0.5) -> np.ndarray:
        """Stronger drift close to U while staying nearly nominal far from U."""
        Q = self.P.copy()
        cutoff = max(1, int(self.S * safe_zone_frac))
        Q_tilt = self.make_tilted_attack(boost)
        Q[cutoff : self.S, :] = Q_tilt[cutoff : self.S, :]
        return Q

    def max_increment(self, V: np.ndarray) -> float:
        diffs = [abs(float(V[s + 1] - V[s])) for s in range(self.S)]
        return float(max(diffs))

    def local_max_increment(self, V: np.ndarray, s: int) -> float:
        if s <= 0 or s >= self.S:
            return 1.0
        return float(max(abs(V[s + 1] - V[s]), abs(V[s - 1] - V[s]), 1e-12))

    def local_max_increment_batch(self, V: np.ndarray, states: np.ndarray) -> np.ndarray:
        table = np.array([self.local_max_increment(V, s) for s in range(self.n_states)], dtype=np.float64)
        return table[states]

    def step_batch(self, Q: np.ndarray, states: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        return sample_categorical_batch(Q, states, rng)

    def is_safe(self, states: np.ndarray) -> np.ndarray:
        return self.safe_mask[states]

    def is_unsafe(self, states: np.ndarray) -> np.ndarray:
        return self.unsafe_mask[states]

    def is_terminal(self, states: np.ndarray) -> np.ndarray:
        return self.safe_mask[states] | self.unsafe_mask[states]


class Grid2DEnv:
    """Exact N x N 2D stochastic gridworld MDP.

    - Bottom row (r = 0): safe absorbing goal set G (h = 0).
    - Top row (r = size - 1): unsafe absorbing set U (h = 1).
    - Interior moves nominally toward goal (-r) with stronger probability than (+r).
    """

    def __init__(
        self,
        size: int = 15,
        p_down: float = 0.38,
        p_up: float = 0.18,
        p_left: float = 0.17,
        p_right: float = 0.17,
        name: Optional[str] = None,
    ):
        if size < 4:
            raise ValueError("size must be >= 4")
        total = p_down + p_up + p_left + p_right
        if total > 1.0 + 1e-12 or min(p_down, p_up, p_left, p_right) < 0.0:
            raise ValueError("Invalid grid transition probabilities")

        self.size = int(size)
        self.n_states = self.size * self.size
        self.p_down = float(p_down)
        self.p_up = float(p_up)
        self.p_left = float(p_left)
        self.p_right = float(p_right)
        self.p_stay = max(0.0, 1.0 - total)
        self.name = name or f"grid_2d_{self.size}x{self.size}"

        self.safe_mask = np.zeros(self.n_states, dtype=bool)
        self.unsafe_mask = np.zeros(self.n_states, dtype=bool)
        for c in range(self.size):
            self.safe_mask[self.coord_to_idx(0, c)] = True
            self.unsafe_mask[self.coord_to_idx(self.size - 1, c)] = True

        self.P = self._build_matrix(self.p_down, self.p_up, self.p_left, self.p_right, self.p_stay)
        self.h = solve_hitting_probability(self.P, self.safe_mask, self.unsafe_mask)
        self.Q_h = build_doob_h_transform(self.P, self.h, self.safe_mask, self.unsafe_mask)

    def coord_to_idx(self, r: int, c: int) -> int:
        return int(r) * self.size + int(c)

    def idx_to_coord(self, idx: np.ndarray | int):
        idx_arr = np.asarray(idx)
        return idx_arr // self.size, idx_arr % self.size

    def _build_matrix(self, p_down: float, p_up: float, p_left: float, p_right: float, p_stay: float) -> np.ndarray:
        P = np.zeros((self.n_states, self.n_states), dtype=np.float64)
        for r in range(self.size):
            for c in range(self.size):
                s = self.coord_to_idx(r, c)
                if self.safe_mask[s] or self.unsafe_mask[s]:
                    P[s, s] = 1.0
                    continue
                P[s, self.coord_to_idx(r - 1, c)] += p_down
                P[s, self.coord_to_idx(r + 1, c)] += p_up
                P[s, self.coord_to_idx(r, max(0, c - 1))] += p_left
                P[s, self.coord_to_idx(r, min(self.size - 1, c + 1))] += p_right
                P[s, s] += p_stay
        return P

    def make_loose_certificate(self, slack: float = 0.05) -> np.ndarray:
        return apply_certificate_slack(self.h, slack, self.safe_mask, self.unsafe_mask)

    def make_tilted_attack(self, boost_up: float = 0.32) -> np.ndarray:
        p_up = min(0.90, self.p_up + boost_up)
        rem = 1.0 - p_up
        base_rem = self.p_down + self.p_left + self.p_right + self.p_stay + 1e-12
        return self._build_matrix(
            p_down=rem * (self.p_down / base_rem),
            p_up=p_up,
            p_left=rem * (self.p_left / base_rem),
            p_right=rem * (self.p_right / base_rem),
            p_stay=rem * (self.p_stay / base_rem),
        )

    def local_max_increment_batch(self, V: np.ndarray, states: np.ndarray) -> np.ndarray:
        diffs = np.abs(V[None, :] - V[:, None])
        mask = (self.P > 0.0).astype(np.float64)
        table = np.maximum(np.max(diffs * mask, axis=1), 1e-12)
        table[self.safe_mask | self.unsafe_mask] = 1.0
        return table[states]

    def step_batch(self, Q: np.ndarray, states: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        return sample_categorical_batch(Q, states, rng)

    def is_safe(self, states: np.ndarray) -> np.ndarray:
        return self.safe_mask[states]

    def is_unsafe(self, states: np.ndarray) -> np.ndarray:
        return self.unsafe_mask[states]

    def is_terminal(self, states: np.ndarray) -> np.ndarray:
        return self.safe_mask[states] | self.unsafe_mask[states]


def make_chain_variant(variant: str):
    """Factory for B1 variants defined in configs/issta_full_matrix.yaml."""
    if variant == "fine_S40":
        env = ChainEnv(S=40, p_plus=0.45, p_minus=0.45, name="fine_S40")
        return env, 8
    if variant == "coarse_S6":
        env = ChainEnv(S=6, p_plus=0.45, p_minus=0.45, name="coarse_S6")
        return env, 1
    if variant == "small_eps_S25":
        env = ChainEnv(S=25, p_plus=0.30, p_minus=0.55, name="small_eps_S25")
        return env, 15
    if variant == "grid_2d_15x15":
        env = Grid2DEnv(size=15, name="grid_2d_15x15")
        return env, env.coord_to_idx(7, 7)
    raise ValueError(f"Unknown B1 variant: {variant}")
