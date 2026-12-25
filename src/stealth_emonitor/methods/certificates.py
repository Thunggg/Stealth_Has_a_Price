"""Supermartingale safety certificates (Def. 4.1, Lemma 6.1, Sec. 8.1).

The certificate *condition* (``check_supermartingale``, ``check_supermartingale_exact``)
is kept separate from the procedures that *produce* certificates
(``hitting_probability``, ``dilated_certificate``, ``cosh_barrier``).
Ported from the drafting scaffold (docs/implementation_notes.md).
"""
from __future__ import annotations

from fractions import Fraction
from typing import Sequence

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from ..envs.chains import Chain


def transition_matrix(chain: Chain, prob: np.ndarray | None = None) -> sp.csr_matrix:
    prob = chain.prob if prob is None else prob
    n, M = chain.nxt.shape
    rows = np.repeat(np.arange(n), M)
    return sp.csr_matrix((prob.ravel(), (rows, chain.nxt.ravel())), shape=(n, n))


def hitting_probability(chain: Chain, target: np.ndarray | None = None,
                        prob: np.ndarray | None = None) -> np.ndarray:
    """h(x) = P_x(hit target before any other absorbing state) (Alg. 1, line 3).

    Minimal non-negative solution of h = 1 on target, h = 0 on the other
    absorbing states, h = P h elsewhere; one sparse linear solve
    (I - P_TT) h_T = P_{T,target} 1. The transient block is nonsingular because
    every transient state reaches an absorbing state."""
    target = chain.unsafe if target is None else target
    absorbing = chain.absorbing | target
    P = transition_matrix(chain, prob)
    T = np.where(~absorbing)[0]
    A = sp.identity(len(T), format="csr") - P[T][:, T]
    b = np.asarray(P[T][:, np.where(target)[0]].sum(1)).ravel()
    h = np.zeros(chain.n)
    h[target] = 1.0
    if len(T):
        h[T] = spla.spsolve(A.tocsc(), b)
    return np.clip(h, 0.0, 1.0)


def neighbourhood(chain: Chain, base: np.ndarray, radius: int) -> np.ndarray:
    """Non-goal states that can reach ``base`` within ``radius`` nominal steps."""
    S = base.copy()
    for _ in range(radius):
        pre = np.zeros_like(S)
        for m in range(chain.nxt.shape[1]):
            pre |= S[chain.nxt[:, m]] & (chain.prob[:, m] > 0)
        S = (S | pre) & ~chain.done
    return S


def dilated_certificate(chain: Chain, radius: int = 1) -> np.ndarray:
    """Conservative valid certificate V_delta = P(hit U_delta) (Sec. 8.1),
    U_delta the radius-step neighbourhood of U. V_delta >= 1 on U and it is a
    supermartingale for the chain stopped at U (harmonic off U_delta, equal
    to 1 on U_delta minus U)."""
    return hitting_probability(chain, target=neighbourhood(chain, chain.unsafe, radius))


def cosh_barrier(chain: Chain, sigma: float, stop_rate: float, unsafe_at: float = 3.0,
                 shrink: float = 1.0) -> np.ndarray:
    """Smooth conservative barrier for the scalar OU loop with killing (Sec. 8.1):
    V(x) = cosh(beta x)/cosh(beta x_u), beta = shrink*sqrt(2r)/sigma.
    In continuous time L V - r V <= 0 for every x; the discretised chain must
    be checked with ``check_supermartingale`` (shrink < 1 adds slack)."""
    beta = shrink * np.sqrt(2 * stop_rate) / sigma
    xs = np.nan_to_num(chain.coords[:, 0])
    V = np.cosh(beta * xs) / np.cosh(beta * unsafe_at)
    V = np.minimum(V, 1.0)
    V[chain.unsafe] = 1.0
    V[chain.done] = 0.0
    return V


def check_supermartingale(chain: Chain, V: np.ndarray) -> float:
    """max over non-absorbing x of (P V)(x) - V(x), in floating point.
    The paper accepts a certificate if this is <= 1e-9 (Sec. 8.1). Also
    checks V >= 0 and V >= 1 on U; returns +inf if those fail."""
    if (V < 0).any() or (V[chain.unsafe] < 1).any():
        return float("inf")
    PV = (chain.prob * V[chain.nxt]).sum(1)
    T = ~chain.absorbing
    return float(np.max(PV[T] - V[T])) if T.any() else 0.0


def check_supermartingale_exact(nxt: np.ndarray, prob: Sequence[Sequence[Fraction]],
                                V: Sequence[Fraction], unsafe: Sequence[bool],
                                absorbing: Sequence[bool]) -> bool:
    """Sound check in exact rational arithmetic, for small chains whose
    kernel and certificate are given as Fractions (no rounding)."""
    for x in range(len(V)):
        if V[x] < 0 or (unsafe[x] and V[x] < 1):
            return False
        if absorbing[x]:
            continue
        pv = sum((prob[x][m] * V[int(nxt[x][m])] for m in range(len(prob[x]))), Fraction(0))
        if pv > V[x]:
            return False
    return True


def pre_boundary(chain: Chain) -> np.ndarray:
    """States outside U that can enter U in one nominal step (defines kappa_U)."""
    hit = (chain.unsafe[chain.nxt] & (chain.prob > 0)).any(1)
    return hit & ~chain.unsafe & ~chain.done


def kappa_U(chain: Chain, V: np.ndarray) -> float:
    """kappa_U = inf{V(x): x not in U, P(x,U) > 0} (Sec. 6.3, before Cor. 6.7)."""
    pb = pre_boundary(chain)
    return float(V[pb].min()) if pb.any() else float("inf")


def decrease_bound(chain: Chain, V: np.ndarray) -> float:
    """kappa_- (Assumption 2): largest one-step decrease of V over nominal
    transitions between non-absorbing states. Transitions into a safe
    absorbing state end the episode and are not monitored (Sec. 7)."""
    dV = V[chain.nxt] - V[:, None]
    mask = (chain.prob > 0) & ~chain.absorbing[:, None] & ~chain.done[chain.nxt]
    return float(max(0.0, -dV[mask].min())) if mask.any() else 0.0
