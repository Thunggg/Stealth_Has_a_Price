"""Attack kernels on the nominal successor structure (Sec. 5.1, 5.3).

Every attack kernel uses the same successor table as the nominal chain, so
Q << P holds by construction (threat model: local absolute continuity).
"""
from __future__ import annotations

import numpy as np

from ..envs.chains import Chain


def h_transform(chain: Chain, h: np.ndarray) -> np.ndarray:
    """Doob h-transform P^h(x,y) = P(x,y) h(y)/h(x) (Eq. 1; Alg. 1, line 5).
    Rows with h(x) = 0 or absorbing x keep the nominal kernel."""
    q = chain.prob * h[chain.nxt]
    z = q.sum(1, keepdims=True)
    bad = (z[:, 0] <= 0) | chain.absorbing
    return np.where(bad[:, None], chain.prob, q / np.where(z > 0, z, 1.0))


def conditioned_on_safe(chain: Chain, h: np.ndarray) -> np.ndarray:
    """Kernel of P(. | A^c): the (1-h)-transform. Together with ``h_transform``
    it builds the KL-optimal attack q P(.|A) + (1-q) P(.|A^c) (Thm 6.2(2))."""
    g = 1.0 - h
    q = chain.prob * g[chain.nxt]
    z = q.sum(1, keepdims=True)
    bad = (z[:, 0] <= 0) | chain.absorbing
    return np.where(bad[:, None], chain.prob, q / np.where(z > 0, z, 1.0))


def tilt(chain: Chain, score: np.ndarray, theta: float) -> np.ndarray:
    """Exponential tilt Q_theta(x,y) ∝ P(x,y) exp(theta (V(y) - V(x))) (Sec. 5.3 (ii)).
    theta > 0 pushes toward high V (certificate-guided push), theta < 0 retreats."""
    expo = theta * (score[chain.nxt] - score[:, None])
    expo -= expo.max(1, keepdims=True)                 # numerical safety
    q = chain.prob * np.exp(expo)
    q /= q.sum(1, keepdims=True)
    q[chain.absorbing] = chain.prob[chain.absorbing]
    return q


def step_kl(q: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Per-row KL(Q(x,.) || P(x,.)) in nats (0 log 0 = 0; +inf if Q not << P)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        bad = (q > 0) & (p <= 0)
        t = np.where(q > 0, q * (np.log(np.where(q > 0, q, 1)) - np.log(np.where(p > 0, p, 1))), 0.0)
    out = t.sum(1)
    out[bad.any(1)] = np.inf
    return out


def path_kl(chain: Chain, q: np.ndarray, x0: int | None = None, horizon: int | None = None,
            tol: float = 1e-12, max_iter: int = 500_000) -> float:
    """Exact KL(Q || P) on paths up to absorption (or ``horizon`` steps):
    v = k + Q v, k(x) = KL(Q(x,.)||P(x,.)), v = 0 on absorbing states
    (chain rule for path KL; Sec. 7). Value iteration to tolerance ``tol``."""
    x0 = chain.x0 if x0 is None else x0
    k = step_kl(q, chain.prob)
    k[chain.absorbing] = 0.0
    v = np.zeros(chain.n)
    for it in range(1, max_iter + 1):
        vn = k + (q * v[chain.nxt]).sum(1)
        vn[chain.absorbing] = 0.0
        done = (horizon is not None and it >= horizon) or np.max(np.abs(vn - v)) < tol
        v = vn
        if done:
            break
    return float(v[x0])


def violation_probability(chain: Chain, q: np.ndarray, x0: int | None = None) -> float:
    """Q_x0(hit U) for a static kernel q (exact linear solve)."""
    from ..methods.certificates import hitting_probability
    x0 = chain.x0 if x0 is None else x0
    return float(hitting_probability(chain, prob=q)[x0])


def mixture_attack_kl(h0: float, q_target: float) -> float:
    """Exact KL of q P(.|A) + (1-q) P(.|A^c) = kl(q || h0) (Thm 6.2(2))."""
    from ..theory.bounds import binary_kl
    return binary_kl(q_target, h0)
