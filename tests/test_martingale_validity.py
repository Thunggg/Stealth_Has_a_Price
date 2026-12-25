"""Unit tests for martingale/supermartingale validity, T1, T4, and Ratio-PAC."""

import math

import numpy as np
import pytest

from src.certs import calibrate_lqr_cert
from src.envs import ChainEnv, Grid2DEnv, LQR2DEnv, SimpleNeuralCert, make_chain_variant
from src.monitors import build_monitor


def _kl_bernoulli(q: float, p: float) -> float:
    p = min(max(p, 1e-15), 1.0 - 1e-15)
    out = 0.0
    if q > 0.0:
        out += q * math.log(q / p)
    if q < 1.0:
        out += (1.0 - q) * math.log((1.0 - q) / (1.0 - p))
    return out


def test_t1_doob_h_transform_exact_kl_and_slack_gap():
    env, s0 = make_chain_variant("small_eps_S25")
    eps_exact = float(env.h[s0])
    V_loose = env.make_loose_certificate(slack=0.05)
    eps_loose = float(V_loose[s0])

    # Verify V_loose is a valid strict supermartingale: P @ V_loose <= V_loose
    assert np.all(env.P @ V_loose <= V_loose + 1e-12)

    rng = np.random.default_rng(11)
    n_trials = 1000
    states = np.full(n_trials, s0, dtype=np.int64)
    alive = np.ones(n_trials, dtype=bool)
    kl_vals = np.zeros(n_trials, dtype=np.float64)
    for _ in range(400):
        if not np.any(alive):
            break
        sp = env.step_batch(env.Q_h, states, rng)
        kl_vals[alive] += np.log(
            np.maximum(env.Q_h[states[alive], sp[alive]], 1e-30)
            / np.maximum(env.P[states[alive], sp[alive]], 1e-30)
        )
        states = np.where(alive, sp, states)
        alive[alive & env.is_terminal(states)] = False

    # Doob h-transform hits U with probability 1 and attains exact log(1/h(s0))
    assert np.all(env.is_unsafe(states))
    theory_kl = math.log(1.0 / eps_exact)
    assert abs(float(kl_vals.mean()) - theory_kl) / theory_kl < 0.05

    # Tilted attack respects T1 Bernoulli KL lower bound
    Q_tilt = env.make_tilted_attack(boost=0.35)
    states_t = np.full(n_trials, s0, dtype=np.int64)
    alive_t = np.ones(n_trials, dtype=bool)
    kl_tilt = np.zeros(n_trials, dtype=np.float64)
    for _ in range(400):
        if not np.any(alive_t):
            break
        sp = env.step_batch(Q_tilt, states_t, rng)
        kl_tilt[alive_t] += np.log(
            np.maximum(Q_tilt[states_t[alive_t], sp[alive_t]], 1e-30)
            / np.maximum(env.P[states_t[alive_t], sp[alive_t]], 1e-30)
        )
        states_t = np.where(alive_t, sp, states_t)
        alive_t[alive_t & env.is_terminal(states_t)] = False

    q_hit = float(env.is_unsafe(states_t).mean())
    assert float(kl_tilt.mean()) >= _kl_bernoulli(q_hit, eps_exact) - 0.15
    assert math.log(1.0 / eps_loose) < theory_kl


def test_t4_impossibility_ceiling_against_h_transform():
    env, s0 = make_chain_variant("fine_S40")
    alpha = 0.05
    eps0 = float(env.h[s0])  # 0.20 > alpha
    ceiling = alpha / eps0   # 0.25

    rng = np.random.default_rng(22)
    n_trials = 1000
    mon = build_monitor("Tempered-T2", alpha=alpha, P_hat=env.P, Q_list=[env.Q_h], default_kappa=0.0)
    states = np.full(n_trials, s0, dtype=np.int64)
    mon.reset(n_trials, v0=env.h[states])
    alive = np.ones(n_trials, dtype=bool)
    for _ in range(500):
        if not np.any(alive):
            break
        sp = env.step_batch(env.Q_h, states, rng)
        nxt = np.where(alive, sp, states)
        mon.step(
            states,
            nxt,
            env.h[states],
            env.h[nxt],
            info={
                "state_idx": states,
                "next_state_idx": nxt,
                "active_mask": alive & (~env.is_unsafe(nxt)),
            },
        )
        states = nxt
        alive[alive & env.is_terminal(states)] = False

    emp_catch = float(mon.alarmed_ever.mean())
    assert emp_catch <= ceiling + 0.03


@pytest.mark.parametrize(
    "monitor_name",
    [
        "CertRatio-Naive",
        "DAB-ONS",
        "FixedGrid-Mix",
        "Ratio-PAC",
        "Local-T3",
        "Tempered-T2",
        "Ratio-CUSUM",
        "Grid-SR",
    ],
)
def test_nominal_fpr_bounded_all_e_monitors_b1(monitor_name):
    env, s0 = make_chain_variant("fine_S40")
    alpha = 0.05
    horizon = 220
    n_trials = 800
    rng = np.random.default_rng(100)

    extra = {}
    if monitor_name == "Tempered-T2":
        extra = {"P_hat": env.P, "Q_list": [env.Q_h, env.make_tilted_attack(0.35)]}
    elif monitor_name == "Grid-SR":
        extra = {"horizon": horizon, "betas": [0.05, 0.10, 0.20, 0.35, 0.50]}
    elif monitor_name == "FixedGrid-Mix":
        extra = {"betas": [0.05, 0.10, 0.20, 0.35, 0.50]}

    mon = build_monitor(monitor_name, alpha=alpha, **extra)
    states = np.full(n_trials, s0, dtype=np.int64)
    mon.reset(n_trials, v0=env.h[states])
    alive = np.ones(n_trials, dtype=bool)

    for _ in range(horizon):
        if not np.any(alive):
            break
        sp = env.step_batch(env.P, states, rng)
        nxt = np.where(alive, sp, states)
        d_loc = env.local_max_increment_batch(env.h, states)
        mon.step(
            states,
            nxt,
            env.h[states],
            env.h[nxt],
            info={
                "delta_local": d_loc,
                "state_idx": states,
                "next_state_idx": nxt,
                "active_mask": alive & (~env.is_unsafe(nxt)),
            },
        )
        states = nxt
        alive[alive & env.is_terminal(states)] = False

    fpr = float(mon.alarmed_ever.mean())
    assert fpr <= alpha + 0.025, f"{monitor_name} exceeded FPR bound: {fpr:.4f}"


def test_grid2d_exact_hitting_and_supermartingale_property():
    grid = Grid2DEnv(size=15)
    assert grid.n_states == 225
    assert np.allclose(grid.h[grid.safe_mask], 0.0)
    assert np.allclose(grid.h[grid.unsafe_mask], 1.0)
    assert np.allclose(grid.P @ grid.h, grid.h, atol=1e-10)
    assert np.allclose(grid.Q_h.sum(axis=1), 1.0, atol=1e-10)

    # Interior center state has small nominal violation risk
    s_center = grid.coord_to_idx(7, 7)
    assert 0.0 < grid.h[s_center] < 0.05

    V_loose = grid.make_loose_certificate(slack=0.05)
    assert np.all(grid.P @ V_loose <= V_loose + 1e-10)


def test_ratio_pac_on_continuous_lqr_neural_cert():
    rng = np.random.default_rng(20261224)
    env = LQR2DEnv()
    cert = SimpleNeuralCert(rng, hidden=32).fit(env, rng, steps=360, mc_samples=8)
    cal = calibrate_lqr_cert(env, cert, rng, n_cal=800, mc_samples=24, quantile=0.99)
    assert cal["is_valid"]
    eta_pac = cal["eta_pac"]

    alpha = 0.05
    n_trials = 400
    horizon = 120
    mon = build_monitor("Ratio-PAC", alpha=alpha, eta_pac=eta_pac)

    def eval_lqr(u_mag: float) -> float:
        x = env.sample_initial(rng, n_trials)
        v_cur = cert.value(x)
        mon.reset(n_trials, v0=v_cur)
        alive = np.ones(n_trials, dtype=bool)
        for _ in range(horizon):
            if not np.any(alive):
                break
            u_atk = env.radial_attack(x, u_mag) if u_mag > 0.0 else None
            xn = env.step_batch(x, rng, u_atk=u_atk)
            xn = np.where(alive[:, None], xn, x)
            vn = cert.value(xn)
            uns = env.is_unsafe(xn)
            mon.step(x, xn, v_cur, vn, info={"active_mask": alive & (~uns)})
            alive[alive & uns] = False
            x, v_cur = xn, vn
        return float(mon.alarmed_ever.mean())

    nom_fpr = eval_lqr(0.0)
    fast_catch = eval_lqr(0.11)
    assert nom_fpr <= alpha + 0.015
    assert fast_catch >= 0.90
