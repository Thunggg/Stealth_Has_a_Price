"""Hitting probabilities, certificates and the stealth budget map."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla


def transition_matrix(chain, prob=None):
    prob = chain.prob if prob is None else prob
    n, M = chain.nxt.shape
    rows = np.repeat(np.arange(n), M)
    return sp.csr_matrix((prob.ravel(), (rows, chain.nxt.ravel())), shape=(n, n))


def hitting_probability(chain, target=None):
    """h(x) = P_x(hit target before any other absorbing state).

    Solves h = 1 on target, h = 0 on other absorbing states, h = P h elsewhere
    (minimal nonnegative solution; the transient block is nonsingular because
    every transient state reaches an absorbing state)."""
    target = chain.unsafe if target is None else target
    absorbing = chain.absorbing | target
    P = transition_matrix(chain)
    T = np.where(~absorbing)[0]
    A = sp.identity(len(T), format="csr") - P[T][:, T]
    b = np.asarray(P[T][:, np.where(target)[0]].sum(1)).ravel()
    h = np.zeros(chain.n)
    h[target] = 1.0
    h[T] = spla.spsolve(A.tocsc(), b)
    return np.clip(h, 0.0, 1.0)


def dilated_certificate(chain, radius=1):
    """A conservative but valid certificate: V_delta(x) = P_x(hit U_delta),
    with U_delta the set of non-goal states within `radius` steps of U.
    V_delta >= 1 on U, and V_delta is a supermartingale for the chain stopped
    at U (harmonic off U_delta, equal to 1 on U_delta \\ U)."""
    U = chain.unsafe.copy()
    frontier = U.copy()
    for _ in range(radius):
        pre = np.zeros_like(U)
        # states that can step into the current set
        for m in range(chain.nxt.shape[1]):
            pre |= frontier[chain.nxt[:, m]] & (chain.prob[:, m] > 0)
        frontier = (frontier | pre) & ~chain.done
    V = hitting_probability(chain, target=frontier)
    return V


def check_supermartingale(chain, V, tol=1e-9):
    """Max over transient states of (P V)(x) - V(x); <= tol for a valid certificate."""
    PV = (chain.prob * V[chain.nxt]).sum(1)
    T = ~chain.absorbing
    return float(np.max(PV[T] - V[T]))


def pre_boundary(chain):
    """States outside U that can enter U in one step."""
    hit = (chain.unsafe[chain.nxt] & (chain.prob > 0)).any(1)
    return hit & ~chain.unsafe & ~chain.done


def stealth_budget(V):
    """Certificate-implied lower bound on the KL cost (nats) of forcing a sure
    violation from each state: log(1 / V(x)) (Theorem 1)."""
    with np.errstate(divide="ignore"):
        return np.log(1.0 / np.clip(V, 1e-300, None))


def cosh_barrier(chain, sigma, stop_rate, unsafe_at=3.0, shrink=1.0):
    """Smooth conservative barrier for the scalar OU closed loop with killing:
    V(x) = cosh(beta x) / cosh(beta x_u), beta = shrink * sqrt(2 r) / sigma.
    In continuous time L V - r V <= 0 holds for every x (the drift term only
    helps), so V is a supermartingale certificate; the discretised chain is
    checked numerically with `check_supermartingale` and `shrink` < 1 adds slack."""
    beta = shrink * np.sqrt(2 * stop_rate) / sigma
    xs = chain.coords[:, 0]
    V = np.cosh(beta * np.nan_to_num(xs)) / np.cosh(beta * unsafe_at)
    V = np.minimum(V, 1.0)
    V[chain.unsafe] = 1.0
    V[chain.done] = 0.0
    return V


def decrease_bound(chain, V):
    """kappa_minus: largest one-step decrease of V over transitions between
    non-absorbing states that have positive nominal probability (the 'loss
    bound' that Giacobbe et al. assume the monitor can compute). Transitions
    into a safe absorbing state end the episode and are not monitored."""
    dV = V[chain.nxt] - V[:, None]
    mask = (chain.prob > 0) & ~chain.absorbing[:, None] & ~chain.done[chain.nxt]
    return float(max(0.0, -dV[mask].min()))
