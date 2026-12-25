"""Closed-form statements of Sec. 6, used by the theory checks and plots.

Every function returns a quantity that the paper states analytically. None of
them is an experimental result.
"""
from __future__ import annotations

import math

import numpy as np


def binary_kl(q, p):
    """kl(q || p) = q log(q/p) + (1-q) log((1-q)/(1-p)), in nats (vectorised).
    Uses the conventions 0 log 0 = 0; returns +inf if q > 0 = p or q < 1 = p."""
    q = np.asarray(q, float)
    p = np.asarray(p, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = np.where(q > 0, q * (np.log(q) - np.log(p)), 0.0)
        b = np.where(q < 1, (1 - q) * (np.log1p(-q) - np.log1p(-p)), 0.0)
    out = a + b
    out = np.where((q > 0) & (p <= 0), np.inf, out)
    out = np.where((q < 1) & (p >= 1), np.inf, out)
    return out if out.ndim else float(out)


# ---------------------------------------------------------------- T1 (Thm 6.2)
def t1_lower_bound(q_violation, V0):
    """Thm 6.2(1): KL(Q||P) >= kl(q || h(x0)) >= kl(q || V(x0)) for q >= V(x0).
    Pass V0 = h(x0) for the exact (attained) bound or V0 = V(x0) for the
    model-free bound; returns 0 for q <= V0."""
    q = np.asarray(q_violation, float)
    out = np.where(q > V0, binary_kl(np.clip(q, 0, 1), V0), 0.0)
    return out if out.ndim else float(out)


def t1_sure_violation(V0: float) -> float:
    """Thm 6.2 at q = 1: KL >= log(1/V(x0)); with V = h this is attained by
    the h-transform (Lemma 6.1, Eq. 1)."""
    return math.log(1.0 / V0)


def drift_budget_lower(q_violation_by_n: float, eps: float) -> float:
    """Lemma 6.3: E_Q[sum_{s <= n ^ tau} d_s^+] >= Q(tau <= n) - eps, with
    d_s = E_Q[D_s | F_{s-1}]. Returns the right-hand side."""
    return q_violation_by_n - eps


def expected_positive_drift(chain, q: np.ndarray, V: np.ndarray, n: int) -> float:
    """Exact left-hand side of Lemma 6.3 for a static kernel q:
    E_Q[sum_{s=1}^{n ^ tau} d_s^+], d(x) = sum_y q(x,y) V(y) - V(x), by
    n steps of backward induction (absorbing states contribute 0)."""
    d = np.maximum((q * V[chain.nxt]).sum(1) - V, 0.0)
    d[chain.absorbing] = 0.0
    v = np.zeros(chain.n)
    for _ in range(n):
        v = d + (q * v[chain.nxt]).sum(1)
        v[chain.absorbing] = 0.0
    return float(v[chain.x0])


def violation_by_n(chain, q: np.ndarray, n: int) -> float:
    """Q_{x0}(tau <= n) for a static kernel q, by backward induction."""
    u = chain.unsafe.astype(float)
    for _ in range(n):
        un = (q * u[chain.nxt]).sum(1)
        un[chain.absorbing] = u[chain.absorbing]
        u = un
    return float(u[chain.x0])


# ---------------------------------------------------------------- T2 (Thm 6.4)
def t2_silent_bound(h0: float, alpha: float, K: int) -> float:
    """Thm 6.4: an attacker in a class of K kernels, monitored by LR-Mix at
    level alpha, violates silently with probability <= K h0 / alpha."""
    return min(1.0, K * h0 / alpha)


def t2_vba_bound(eps: float, alpha: float, K: int, rho_k: float = 1.0) -> float:
    """Thm 6.4 (model-free form): VBA <= rho_k K eps / alpha."""
    return min(1.0, rho_k * K * eps / alpha)


# ---------------------------------------------------------------- T3 (Thm 6.6)
def t3_fixed_lambda_lb(lam: float, dV: float, qv: float, kappa_minus: float) -> float:
    """Thm 6.6(a): for lambda <= 1/(2 kappa_-), log prod(1 + lam D) >=
    lam (V_t - V_0) - lam^2 QV_t, pathwise."""
    if lam > 0.5 / kappa_minus + 1e-15:
        raise ValueError("Thm 6.6(a) needs lambda <= 1/(2 kappa_-)")
    return lam * dV - lam * lam * qv


def t3_relative_lb(rho: float, V0: float, Vt: float) -> float:
    """Thm 6.6(b): relative bets rho/V(x_{s-1}), rho in (0,1], give
    log M_t >= rho log(V_t/V_0)."""
    return rho * math.log(Vt / V0)


def mixture_penalty(G: int) -> float:
    """Thm 6.6(c): the uniform mixture loses at most log |G| against its best
    component."""
    return math.log(G)


def tripwire_theta(lam: float, c: float, eps: float, alpha: float, G: int = 1) -> float:
    """Cor. 6.7: Theta_j = (lam (c - eps) - log(|G|/alpha)) / lam^2. Every
    path that reaches level c with QV <= Theta_j is caught before tau."""
    return (lam * (c - eps) - math.log(G / alpha)) / lam ** 2


def tripwire_caught(lam: float, c: float, eps: float, alpha: float, qv: float, G: int = 1) -> bool:
    return qv <= tripwire_theta(lam, c, eps, alpha, G)


# ---------------------------------------------------------------- T4 (Thm 6.8)
def t4_alarm_bound(alpha: float, h0: float) -> float:
    """Thm 6.8: under the h-transform P^h, any level-alpha monitor alarms with
    probability <= alpha / h0."""
    return min(1.0, alpha / h0)


def dichotomy_regime(eps: float, alpha: float) -> str:
    """Cor. 6.9: if eps << alpha the certificate already protects (VBA is
    small by T2); if eps >> alpha no level-alpha monitor can catch the
    cheapest attack (T4)."""
    r = eps / alpha
    return "certificate_protects" if r < 1 else "no_monitor_can_catch"


# ---------------------------------------------------------------- T5 (Thm 6.10)
def t5_false_alarm_bound(n: int, A: float) -> float:
    """Thm 6.10(a): an e-detector with threshold A has E[T] >= A and
    P(T <= n) <= n / A under the null."""
    return min(1.0, n / A)


def t5_delay_bound(A: float, mu: float, kappa: float) -> float:
    """Thm 6.10(b): post-change drift mu > 0 and |D| <= kappa give
    E[delay] <= 4 kappa^2 (log A + 1/2) / mu^2 with lambda = mu / (2 kappa^2)."""
    return 4.0 * kappa ** 2 * (math.log(A) + 0.5) / mu ** 2


def t5_violation_before_alarm(A: float, mu: float, kappa: float, m: float) -> float:
    """Thm 6.10(c): if V(x_{nu-1}) <= 1 - m kappa, Q(tau <= T | F_{nu-1}) <=
    4 kappa^2 (log A + 1/2) / (m mu^2)."""
    return min(1.0, t5_delay_bound(A, mu, kappa) / m)


def t5_optimal_lambda(mu: float, kappa: float) -> float:
    return mu / (2.0 * kappa ** 2)


# ---------------------------------------------------------------- Prop 6.11
def starvation_sequence(a: float, gamma: float, n: int) -> np.ndarray:
    """Prop. 6.11: increments D = (-gamma a, +a, -gamma a, +a, ...) drive
    DAB's discounted sum to S_{2i-1} = -gamma^{2i-1} a <= 0 before every push,
    so the stake min(max(S/Q, 0), ...) is zero exactly on the push steps."""
    d = np.empty(n)
    d[0::2] = -gamma * a
    d[1::2] = a
    return d


def dab_discounted_sums(d: np.ndarray, gamma: float) -> np.ndarray:
    S = np.zeros(len(d))
    s = 0.0
    for i, x in enumerate(d):
        s = gamma * s + x
        S[i] = s
    return S
