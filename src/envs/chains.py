"""Finite closed-loop Markov chains used in the exact experiments (Sec. 8.1).

Ported from the drafting scaffold ``paper/code/stealth_monitors/envs.py``
(see docs/implementation_notes.md).

A ``Chain`` stores successor tables:
  nxt[s, m]   index of the m-th possible successor of state s
  prob[s, m]  nominal closed-loop probability P(s -> nxt[s, m])
  unsafe      boolean mask of U (absorbing)
  done        boolean mask of safe absorbing states (goal / mission end)
Absorbing states carry a self-loop with probability one.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from ..utils.validation import check_kernel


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
    def n(self) -> int:
        return int(self.nxt.shape[0])

    @property
    def absorbing(self) -> np.ndarray:
        return self.unsafe | self.done

    def with_kernel(self, prob: np.ndarray) -> "Chain":
        """Same successor structure, different probabilities (an attack kernel)."""
        c = copy.copy(self)
        c.prob = prob
        return c


def _finalise(name: str, nxt: np.ndarray, prob: np.ndarray, unsafe: np.ndarray,
              done: np.ndarray, x0: int, coords: np.ndarray) -> Chain:
    absorbing = unsafe | done
    nxt = nxt.copy()
    prob = prob.copy()
    nxt[absorbing] = np.arange(len(nxt))[absorbing, None]
    prob[absorbing] = 0.0
    prob[absorbing, 0] = 1.0
    prob = prob / prob.sum(1, keepdims=True)
    check_kernel(nxt, prob)
    return Chain(name, nxt, prob, unsafe, done, x0, coords)


def grid_nav(dim: int = 2, width: int = 31, p_goal: float = 0.8, p_stop: float = 0.0,
             lava: Sequence[Sequence[int]] | None = None) -> Chain:
    """D-dimensional grid navigation (Nav-2D / Nav-3D, Sec. 8.1, App. B).

    Nominal policy: with probability ``p_goal`` move one cell toward the goal
    corner along a random axis that still reduces the distance; otherwise a
    uniformly random move among the 2D axis moves and 'stay'. Moves are
    clamped at the box. U is an axis-aligned lava box; the goal corner is
    safe and absorbing. Draft defaults: width 31 (2-D) / 15 (3-D), p_goal 0.8,
    lava [20,29]x[2,9] (2-D), [9,13]x[1,4]x[0,14] (3-D) (App. B)."""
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
    mv = np.array(moves)
    M = len(mv) + 1                       # last slot: mission end
    nxt = np.zeros((n + 1, M), int)
    prob = np.zeros((n + 1, M))
    goal = np.full(dim, W - 1)
    for s in range(n):
        c = coords[s]
        for k, m in enumerate(mv):
            cc = np.clip(c + m, 0, W - 1)
            nxt[s, k] = np.ravel_multi_index(tuple(cc), shape)
        prob[s, : len(mv)] = (1 - p_goal) / len(mv)
        axes = [d for d in range(dim) if c[d] < goal[d]]
        if axes:
            for d in axes:
                prob[s, 1 + 2 * d] += p_goal / len(axes)
        else:
            prob[s, 0] += p_goal
        prob[s] *= 1 - p_stop
        nxt[s, -1] = n
        prob[s, -1] = p_stop
    coords = np.vstack([coords, -np.ones((1, dim), int)])
    unsafe = np.zeros(n + 1, bool)
    if lava is None:
        lo, hi = int(0.35 * W), int(0.65 * W)
        lava = [(lo, hi)] * dim
    m_ = np.ones(n, bool)
    for d, (a, b) in enumerate(lava):
        m_ &= (coords[:n, d] >= a) & (coords[:n, d] <= b)
    unsafe[:n] = m_
    done = np.zeros(n + 1, bool)
    done[np.ravel_multi_index(tuple(goal), shape)] = True
    done[n] = True
    return _finalise(f"nav{dim}d", nxt, prob, unsafe, done, 0, coords)


def lqr_1d(n_bins: int = 1201, x_max: float = 4.0, a: float = 0.5, k: float = 1.5,
           sigma: float = 1.2, dt: float = 1e-3, unsafe_at: float = 3.0,
           stop_rate: float = 0.5, x0_val: float = 0.0, feedback_loss: float = 0.0) -> Chain:
    """Euler discretisation of dx = (a - k) x dt + sigma dW (Sec. 8.1, App. B).

    Linear state feedback u = -k x (LQR-like gain), grid of ``n_bins`` cells on
    [-x_max, x_max], Gaussian increment truncated at 4 standard deviations with
    weights centred on the exact (unrounded) mean so sub-cell drift is kept.
    |x| >= unsafe_at is unsafe; mission end at rate ``stop_rate`` (probability
    stop_rate*dt per step). ``feedback_loss`` scales the gain (model-error
    ablation, Table 5c). Draft defaults: a=0.5, k=1.5, sigma=1.2, dt=1e-3,
    1201 cells, unsafe |x|>=3, stop rate 0.5."""
    xs = np.linspace(-x_max, x_max, n_bins)
    dx = xs[1] - xs[0]
    kk = k * (1 - feedback_loss)
    sd = sigma * np.sqrt(dt)
    span = int(np.ceil(4 * sd / dx))
    offs = np.arange(-span, span + 1)
    p_stop = stop_rate * dt
    n = n_bins
    M = len(offs) + 1
    nxt = np.zeros((n + 1, M), int)
    prob = np.zeros((n + 1, M))
    for s in range(n):
        mean = xs[s] + (a - kk) * xs[s] * dt
        c = int(np.clip(np.round((mean + x_max) / dx), 0, n - 1))
        idx = np.clip(c + offs, 0, n - 1)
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


def make_env(spec: dict[str, Any]) -> Chain:
    """Build a chain from a config entry {'env': name, 'kw': {...}}."""
    kind = spec["env"]
    kw = dict(spec.get("kw", {}))
    if kind == "nav2d":
        return grid_nav(dim=2, **kw)
    if kind == "nav3d":
        return grid_nav(dim=3, **kw)
    if kind == "lqr1d":
        return lqr_1d(**kw)
    if kind in ("building", "tanks"):
        from .protect_adapter import load_protect_system
        return load_protect_system(kind, **kw)
    raise ValueError(f"unknown env {kind}")


def sample_path(chain: Chain, prob: np.ndarray, horizon: int, rng: np.random.Generator) -> np.ndarray:
    """One path of the chain under kernel ``prob`` (used by tests and the Gym env)."""
    s = chain.x0
    path = [s]
    for _ in range(horizon):
        if chain.absorbing[s]:
            break
        m = rng.choice(prob.shape[1], p=prob[s])
        s = int(chain.nxt[s, m])
        path.append(s)
    return np.array(path)
