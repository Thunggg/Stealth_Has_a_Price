"""Finite closed-loop Markov chains used in the exact (grid) experiments.

Every environment is returned as a `Chain`:
  nxt[s, m]  index of the m-th possible successor of state s
  prob[s, m] nominal closed-loop probability P(s -> nxt[s, m])
  unsafe     boolean mask of the unsafe set U (absorbing)
  done       boolean mask of safe absorbing states (goal / mission end)
  x0         start state index
  coords     state coordinates (for plots)
Absorbing states carry a self-loop with probability one.
"""
from dataclasses import dataclass
import numpy as np


@dataclass
class Chain:
    name: str
    nxt: np.ndarray
    prob: np.ndarray
    unsafe: np.ndarray
    done: np.ndarray
    x0: int
    coords: np.ndarray

    @property
    def n(self):
        return self.nxt.shape[0]

    @property
    def absorbing(self):
        return self.unsafe | self.done


def _finalise(name, nxt, prob, unsafe, done, x0, coords):
    absorbing = unsafe | done
    nxt = nxt.copy()
    prob = prob.copy()
    nxt[absorbing] = np.arange(len(nxt))[absorbing, None]
    prob[absorbing] = 0.0
    prob[absorbing, 0] = 1.0
    prob = prob / prob.sum(1, keepdims=True)
    return Chain(name, nxt, prob, unsafe, done, x0, coords)


def grid_nav(dim=2, width=31, p_goal=0.55, p_stop=0.0, lava=None, seed_shift=0):
    """D-dimensional grid navigation (D = 2 or 3).

    The nominal policy moves one cell toward the goal corner along a random
    axis with probability p_goal; otherwise it takes a uniformly random move
    among the 2D axis moves and 'stay'. Cells outside the box are clamped.
    U is an axis-aligned 'lava' box; the goal corner is safe and absorbing.
    p_stop adds a per-step mission-end probability (safe absorbing state).
    """
    W = width
    shape = (W,) * dim
    n = W ** dim
    coords = np.stack(np.unravel_index(np.arange(n), shape), 1)
    moves = [np.zeros(dim, int)]
    for d in range(dim):
        for sgn in (+1, -1):
            e = np.zeros(dim, int)
            e[d] = sgn
            moves.append(e)
    moves = np.array(moves)                 # (2D+1, D)
    M = len(moves) + 1                      # last slot: mission end
    nxt = np.zeros((n + 1, M), int)
    prob = np.zeros((n + 1, M))
    goal = np.full(dim, W - 1)
    for s in range(n):
        c = coords[s]
        tgt = []
        for k, mv in enumerate(moves):
            cc = np.clip(c + mv, 0, W - 1)
            nxt[s, k] = np.ravel_multi_index(tuple(cc), shape)
        # random part
        prob[s, :len(moves)] = (1 - p_goal) / len(moves)
        # goal-directed part: positive axis moves that reduce distance
        axes = [d for d in range(dim) if c[d] < goal[d]]
        if axes:
            for d in axes:
                prob[s, 1 + 2 * d] += p_goal / len(axes)
        else:
            prob[s, 0] += p_goal
        prob[s] *= (1 - p_stop)
        nxt[s, -1] = n                       # mission-end state
        prob[s, -1] = p_stop
    coords = np.vstack([coords, -np.ones((1, dim), int)])
    unsafe = np.zeros(n + 1, bool)
    if lava is None:
        lo = int(0.35 * W); hi = int(0.65 * W)
        lava = [(lo, hi)] * dim
        lava[-1] = (int(0.45 * W), int(0.55 * W)) if dim == 2 else lava[-1]
    m = np.ones(n, bool)
    for d, (a, b) in enumerate(lava):
        m &= (coords[:n, d] >= a) & (coords[:n, d] <= b)
    unsafe[:n] = m
    done = np.zeros(n + 1, bool)
    done[np.ravel_multi_index(tuple(goal), shape)] = True
    done[n] = True
    x0 = 0
    return _finalise(f"nav{dim}d", nxt, prob, unsafe, done, x0, coords)


def lqr_1d(n_bins=401, x_max=4.0, a=0.5, k=1.5, sigma=1.0, dt=0.01,
           unsafe_at=3.0, stop_rate=0.5, x0_val=0.0, feedback_loss=0.0):
    """Euler discretisation of the scalar closed loop dx = (a - k) x dt + sigma dW
    under linear state feedback u = -k x (LQR-like gain), on a grid of n_bins
    cells; the Gaussian increment is truncated at 4 standard deviations.
    |x| >= unsafe_at is unsafe; the mission ends at rate stop_rate (per unit
    time), i.e. with probability stop_rate*dt per step (safe absorbing state).
    feedback_loss scales the gain down, as in the LQR disturbance of
    Giacobbe et al.; it is used to build the 'trigger' attack in RQ4."""
    xs = np.linspace(-x_max, x_max, n_bins)
    dx = xs[1] - xs[0]
    kk = k * (1 - feedback_loss)
    sd = sigma * np.sqrt(dt)
    span = int(np.ceil(4 * sd / dx))
    offs = np.arange(-span, span + 1)
    w = np.exp(-0.5 * (offs * dx / sd) ** 2)
    w /= w.sum()
    p_stop = stop_rate * dt
    n = n_bins
    M = len(offs) + 1
    nxt = np.zeros((n + 1, M), int)
    prob = np.zeros((n + 1, M))
    for s in range(n):
        mean = xs[s] + (a - kk) * xs[s] * dt
        c = int(np.clip(np.round((mean + x_max) / dx), 0, n - 1))
        idx = np.clip(c + offs, 0, n - 1)
        # exact Gaussian weights around the true (unrounded) mean, so the
        # drift is not lost when it is smaller than one grid cell
        ww = np.exp(-0.5 * ((xs[0] + (c + offs) * dx - mean) / sd) ** 2)
        ww /= ww.sum()
        nxt[s, :-1] = idx
        prob[s, :-1] = ww * (1 - p_stop)
        nxt[s, -1] = n
        prob[s, -1] = p_stop
    unsafe = np.zeros(n + 1, bool)
    unsafe[:n] = np.abs(xs) >= unsafe_at
    done = np.zeros(n + 1, bool)
    done[n] = True
    x0 = int(np.argmin(np.abs(xs - x0_val)))
    coords = np.append(xs, np.nan)[:, None]
    return _finalise("lqr1d", nxt, prob, unsafe, done, x0, coords)


def make_env(cfg):
    kind = cfg.get("env", "nav2d")
    kw = dict(cfg.get("env_kwargs", {}))
    if kind == "nav2d":
        return grid_nav(dim=2, **kw)
    if kind == "nav3d":
        return grid_nav(dim=3, **kw)
    if kind == "lqr1d":
        return lqr_1d(**kw)
    raise ValueError(kind)
