"""Attacks = alternative closed-loop kernels Q on the same successor structure.

An attack is represented by a function attack_prob(state_idx, ctx) -> (B, M)
array of successor probabilities, so adaptive (monitor-aware) attacks can read
the monitor's internal state through `ctx`. Static attacks ignore ctx.
"""
import numpy as np


def h_transform(chain, h):
    """Doob h-transform kernel P^h(x, y) = P(x, y) h(y) / h(x) (Theorem 1)."""
    q = chain.prob * h[chain.nxt]
    z = q.sum(1, keepdims=True)
    bad = (z[:, 0] <= 0) | chain.absorbing
    q = np.where(bad[:, None], chain.prob, q / np.where(z > 0, z, 1))
    return q


def mixture_conditioned(chain, h, q_target):
    """Kernel-level surrogate of q P(.|A) + (1-q) P(.|A^c): we return both
    conditioned kernels; the simulator picks one per trajectory with prob q."""
    qa = h_transform(chain, h)
    g = 1.0 - h
    qc = chain.prob * g[chain.nxt]
    z = qc.sum(1, keepdims=True)
    bad = (z[:, 0] <= 0) | chain.absorbing
    qc = np.where(bad[:, None], chain.prob, qc / np.where(z > 0, z, 1))
    return qa, qc


def tilt(chain, score, theta):
    """Exponential tilting Q(x,y) ∝ P(x,y) exp(theta * score(y)).
    With score = V this is a certificate-guided push (an attacker who knows V);
    it is the discrete analogue of the KL-control attacks of Patil et al."""
    q = chain.prob * np.exp(theta * (score[chain.nxt] - score[:, None]))
    q /= q.sum(1, keepdims=True)
    q[chain.absorbing] = chain.prob[chain.absorbing]
    return q


def step_kl(q, p):
    """Per-state KL(Q(x,.) || P(x,.)) in nats."""
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(q > 0, q * (np.log(q) - np.log(np.where(p > 0, p, 1))), 0.0)
    return t.sum(1)


def path_kl(chain, q, x0, horizon=None, tol=1e-12, max_iter=200000):
    """Exact KL(Q || P) on paths up to absorption (or `horizon` steps):
    E_Q sum_{t < tau} KL(Q(x_t,.) || P(x_t,.)) computed by value iteration."""
    k = step_kl(q, chain.prob)
    k[chain.absorbing] = 0.0
    v = np.zeros(chain.n)
    it = 0
    while True:
        vn = k + (q * v[chain.nxt]).sum(1)
        vn[chain.absorbing] = 0.0
        it += 1
        if horizon is not None and it >= horizon:
            v = vn
            break
        if np.max(np.abs(vn - v)) < tol or it >= max_iter:
            v = vn
            break
        v = vn
    return float(v[x0])


def violation_probability(chain, q, x0):
    """Q_x0(hit U) for a static kernel q."""
    from .certificates import hitting_probability
    import copy
    c = copy.copy(chain)
    c.prob = q
    return float(hitting_probability(c)[x0])
