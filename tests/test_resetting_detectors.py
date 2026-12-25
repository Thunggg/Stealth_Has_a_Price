"""Unit tests for resetting e-detectors (Grid-SR & Ratio-CUSUM) under bet starvation."""

import numpy as np

from src.certs import calibrate_lqr_cert
from src.envs import ChainEnv, LQR2DEnv, SimpleNeuralCert
from src.monitors import build_monitor


def test_grid_sr_recovers_from_burnin_on_discrete_chain():
    env = ChainEnv(S=40, p_plus=0.45, p_minus=0.45)
    s0 = 10
    alpha = 0.05
    t_burn = 120
    horizon = 260
    betas = [0.05, 0.10, 0.20, 0.35, 0.50]
    Q_push = env.make_tilted_attack(boost=0.40)

    rng = np.random.default_rng(55)
    n_trials = 600

    def run_all(starvation: bool):
        dab = build_monitor("DAB-ONS", alpha=alpha)
        gmix = build_monitor("FixedGrid-Mix", alpha=alpha, betas=betas)
        gsr = build_monitor("Grid-SR", alpha=alpha, betas=betas, horizon=horizon)
        mons = [dab, gmix, gsr]

        states = np.full(n_trials, s0, dtype=np.int64)
        for m in mons:
            m.reset(n_trials, v0=env.h[states])
        alive = np.ones(n_trials, dtype=bool)

        for t in range(horizon):
            if not np.any(alive):
                break
            if not starvation:
                sp = env.step_batch(env.P, states, rng)
            elif t < t_burn:
                sp = env.step_batch(env.P, states, rng)
                hi = states >= (s0 + 2)
                lo = states <= max(2, s0 - 2)
                u = rng.random(n_trials)
                sp = np.where(hi, np.where(u < 0.70, states - 1, states), sp)
                sp = np.where(lo, np.where(u < 0.70, states + 1, states), sp)
            else:
                sp = env.step_batch(Q_push, states, rng)

            nxt = np.where(alive, sp, states)
            d_loc = env.local_max_increment_batch(env.h, states)
            info = {"delta_local": d_loc, "active_mask": alive & (~env.is_unsafe(nxt))}
            for m in mons:
                m.step(states, nxt, env.h[states], env.h[nxt], info=info)
            states = nxt
            alive[alive & env.is_terminal(states)] = False

        return {m.name: float(m.alarmed_ever.mean()) for m in mons}

    nom = run_all(starvation=False)
    atk = run_all(starvation=True)

    assert nom["Grid-SR"] <= alpha + 0.02
    assert atk["Grid-SR"] >= 0.90
    assert atk["Grid-SR"] - atk["FixedGrid-Mix"] >= 0.50


def test_ratio_cusum_recovers_from_delayed_trigger_on_lqr_neural_cert():
    rng = np.random.default_rng(20261224)
    env = LQR2DEnv()
    cert = SimpleNeuralCert(rng, hidden=32).fit(env, rng, steps=360, mc_samples=8)
    cal = calibrate_lqr_cert(env, cert, rng, n_cal=800, mc_samples=24, quantile=0.99)
    eta_pac = cal["eta_pac"]

    alpha = 0.05
    t_burn = 60
    horizon = 160
    n_trials = 500
    ratio_betas = [0.20, 0.40, 0.60, 0.80, 1.00]

    def run_all(u_mag: float):
        rat = build_monitor("Ratio-PAC", alpha=alpha, eta_pac=eta_pac)
        dab = build_monitor("DAB-ONS", alpha=alpha, eta_pac=eta_pac)
        gmix = build_monitor("FixedGrid-Mix", alpha=alpha, betas=ratio_betas, eta_pac=eta_pac)
        cusum = build_monitor("Ratio-CUSUM", alpha=alpha, eta_pac=eta_pac, gamma=1.0 / alpha)
        mons = [rat, dab, gmix, cusum]

        x = env.sample_initial(rng, n_trials)
        v_cur = cert.value(x)
        for m in mons:
            m.reset(n_trials, v0=v_cur)
        alive = np.ones(n_trials, dtype=bool)

        for t in range(horizon):
            if not np.any(alive):
                break
            u_atk = env.radial_attack(x, u_mag) if (u_mag > 0.0 and t >= t_burn) else None
            xn = env.step_batch(x, rng, u_atk=u_atk)
            xn = np.where(alive[:, None], xn, x)
            vn = cert.value(xn)
            uns = env.is_unsafe(xn)
            info = {"active_mask": alive & (~uns)}
            for m in mons:
                m.step(x, xn, v_cur, vn, info=info)
            alive[alive & uns] = False
            x, v_cur = xn, vn

        if u_mag == 0.0:
            return {m.name: float(m.alarmed_ever.mean()) for m in mons}
        return {m.name: float((m.alarm_step >= t_burn).mean()) for m in mons}

    nom = run_all(0.0)
    atk = run_all(0.11)

    assert nom["Ratio-CUSUM"] <= alpha + 0.015
    assert atk["Ratio-CUSUM"] >= 0.85
    # Non-resetting e-processes collapse after 60-step nominal burn-in
    assert atk["Ratio-CUSUM"] - max(atk["Ratio-PAC"], atk["DAB-ONS"], atk["FixedGrid-Mix"]) >= 0.50
