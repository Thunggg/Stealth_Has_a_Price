"""Exact hitting-probability solvers and Doob h-transform builders for finite MDPs."""

from __future__ import annotations

import numpy as np


def solve_hitting_probability(
    P: np.ndarray,
    safe_mask: np.ndarray,
    unsafe_mask: np.ndarray,
) -> np.ndarray:
    """Solve h(s) = P_s(hit unsafe before safe) for a finite Markov chain.

    Parameters
    ----------
    P : (S, S) float array
        Row-stochastic nominal transition matrix.
    safe_mask : (S,) bool array
        Absorbing safe target set G where h = 0.
    unsafe_mask : (S,) bool array
        Absorbing unsafe set U where h = 1.
    """
    P = np.asarray(P, dtype=np.float64)
    safe_mask = np.asarray(safe_mask, dtype=bool)
    unsafe_mask = np.asarray(unsafe_mask, dtype=bool)
    n_states = P.shape[0]
    if P.shape != (n_states, n_states):
        raise ValueError(f"Expected square transition matrix, got {P.shape}")
    if np.any(safe_mask & unsafe_mask):
        raise ValueError("safe_mask and unsafe_mask must be disjoint")

    h = np.zeros(n_states, dtype=np.float64)
    h[unsafe_mask] = 1.0

    interior_idx = np.where(~(safe_mask | unsafe_mask))[0]
    if interior_idx.size == 0:
        return h

    A = np.eye(interior_idx.size, dtype=np.float64) - P[np.ix_(interior_idx, interior_idx)]
    b = P[np.ix_(interior_idx, unsafe_mask)].sum(axis=1)
    try:
        h_int = np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        h_int, _, _, _ = np.linalg.lstsq(A, b, rcond=None)

    h[interior_idx] = np.clip(h_int, 0.0, 1.0)
    return h


def build_doob_h_transform(
    P: np.ndarray,
    h: np.ndarray,
    safe_mask: np.ndarray,
    unsafe_mask: np.ndarray,
) -> np.ndarray:
    """Construct the exact Doob h-transform kernel Q_h(s'|s) = P(s'|s) * h(s') / h(s).

    Under Q_h, any state with h(s) > 0 reaches the unsafe set with probability 1
    while minimizing KL(Q || P) (Theorem 1).
    """
    P = np.asarray(P, dtype=np.float64)
    h = np.asarray(h, dtype=np.float64)
    safe_mask = np.asarray(safe_mask, dtype=bool)
    unsafe_mask = np.asarray(unsafe_mask, dtype=bool)
    n_states = P.shape[0]

    Q_h = P.copy()
    for s in range(n_states):
        if safe_mask[s] or unsafe_mask[s]:
            Q_h[s, :] = 0.0
            Q_h[s, s] = 1.0
            continue
        if h[s] <= 0.0:
            continue
        row = P[s, :] * (h / h[s])
        total = float(row.sum())
        if total > 0.0:
            Q_h[s, :] = row / total
        else:
            Q_h[s, :] = P[s, :]
    return Q_h


def apply_certificate_slack(
    h: np.ndarray,
    slack: float,
    safe_mask: np.ndarray,
    unsafe_mask: np.ndarray,
) -> np.ndarray:
    """Create a valid loose supermartingale V >= h with controlled slack in [0, 1)."""
    if not (0.0 <= slack < 1.0):
        raise ValueError(f"slack must be in [0, 1), got {slack}")
    V = (1.0 - slack) * np.asarray(h, dtype=np.float64) + slack
    V[np.asarray(safe_mask, dtype=bool)] = 0.0
    V[np.asarray(unsafe_mask, dtype=bool)] = 1.0
    return V
