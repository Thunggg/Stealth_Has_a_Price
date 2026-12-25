"""Vectorised Monte-Carlo simulation of B trajectories under an (adaptive)
attacker, with several monitors running on the same paths (Sec. 7.1).

Ported from the draft's scaffold (code/stealth_monitors/sim.py) with the same
random-number consumption, so a fixed seed reproduces the scaffold outputs.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

from .attacks.kernels import step_kl
from .envs.chains import Chain


def simulate(chain: Chain, V: np.ndarray, attack, monitors: Sequence, B: int = 2000,
             H: int = 400, alpha: float = 0.05, rng=None, c_level: float | None = None,
             record_paths: int = 0) -> dict:
    """Returns per-trajectory arrays:
      tau        first time in U (-1 if none within H)
      kl         realised path log-likelihood-ratio cost sum KL(Q(x_t,.)||P(x_t,.))
      qv         quadratic variation sum D_t^2
      qv_at_c    QV at sigma_c = first time V >= c_level (NaN if never)
      alarm_<m>  first alarm time of monitor m at level alpha (-1 if none)
      runmax_<m> running max of log M over the whole run
      premax_<m> running max of log M strictly before tau (NaN if no violation)
    A transition into a safe absorbing state ends the episode and is not fed
    to the monitors."""
    rng = np.random.default_rng(rng)
    s = np.full(B, chain.x0)
    V0 = np.full(B, V[chain.x0])
    for m in monitors:
        m.reset(B, V0)
    thr = np.log(1.0 / alpha)
    tau = np.full(B, -1)
    alarm = {m.name: np.full(B, -1) for m in monitors}
    kl = np.zeros(B)
    qv = np.zeros(B)
    qv_at_c = np.full(B, np.nan)
    hit_c = np.full(B, -1)
    runmax = {m.name: np.zeros(B) for m in monitors}
    premax_tau = {m.name: np.full(B, np.nan) for m in monitors}
    alive = ~chain.absorbing[s]
    paths = [s[:record_paths].copy()] if record_paths else None
    steps = 0
    for t in range(1, H + 1):
        if not alive.any():
            break
        steps += int(alive.sum())
        q = attack.kernel(s, t, monitors)
        p = chain.prob[s]
        kl += np.where(alive, step_kl(q, p), 0.0)
        cum = np.cumsum(q, 1)
        u = rng.random(B)[:, None]
        midx = np.minimum((u > cum).sum(1), q.shape[1] - 1)
        s_new = chain.nxt[s, midx]
        s_new = np.where(alive, s_new, s)
        Vp, Vn = V[s], V[s_new]
        qv += np.where(alive, (Vn - Vp) ** 2, 0.0)
        mon_active = alive & ~chain.done[s_new]
        for m in monitors:
            m.update(Vp, Vn, mon_active, (s, midx))
        newly_unsafe = alive & chain.unsafe[s_new]
        for m in monitors:
            premax_tau[m.name] = np.where(newly_unsafe, runmax[m.name], premax_tau[m.name])
            runmax[m.name] = np.where(mon_active, np.maximum(runmax[m.name], m.stat), runmax[m.name])
        tau = np.where(newly_unsafe & (tau < 0), t, tau)
        if c_level is not None:
            reach = alive & (Vn >= c_level) & (hit_c < 0)
            qv_at_c = np.where(reach, qv, qv_at_c)
            hit_c = np.where(reach, t, hit_c)
        for m in monitors:
            a = alarm[m.name]
            fire = alive & (m.stat >= thr) & (a < 0)
            alarm[m.name] = np.where(fire, t, a)
        s = s_new
        alive = alive & ~chain.absorbing[s]
        if paths is not None:
            paths.append(s[:record_paths].copy())
    out: dict = dict(tau=tau, kl=kl, qv=qv, qv_at_c=qv_at_c, hit_c=hit_c, env_steps=steps)
    for k, v in alarm.items():
        out["alarm_" + k] = v
        out["runmax_" + k] = runmax[k]
        out["premax_" + k] = premax_tau[k]
    if record_paths:
        out["_paths"] = np.array(paths)
    return out
