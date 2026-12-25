"""Unit tests for Tempered-T2 numerical stability and misspecification robustness."""

import math

import numpy as np

from src.envs import ChainEnv, LQR2DEnv
from src.monitors import build_monitor


def test_tempered_t2_log_mean_exp_numerical_stability():
    # Huge synthetic log-LRs (+1000 and -1000) must produce finite outputs without overflow/underflow.
    mon = build_monitor("Tempered-T2", alpha=0.05, n_hypotheses=3)
    mon.reset(batch_size=4)
    huge_llrs = np.array(
        [
            [900.0, -900.0, 0.0],
            [-950.0, -900.0, -1000.0],
            [500.0, 500.0, 500.0],
            [0.0, 0.0, 0.0],
        ],
        dtype=np.float64,
    )
    mon.step(None, None, np.ones(4), np.ones(4), info={"log_lrs_step": huge_llrs, "kappa_step": 0.0})
    assert np.all(np.isfinite(mon.log_score))
    assert math.isclose(mon.log_score[0], 900.0 - math.log(3.0), rel_tol=1e-9)
    assert math.isclose(mon.log_score[2], 500.0, rel_tol=1e-9)


def test_tempered_t2_discrete_violation_before_alarm_bound():
    env = ChainEnv(S=25, p_plus=0.30, p_minus=0.55)
    s0 = 15
    eps = float(env.h[s0])
    alpha = 0.05
    attacks = [
        env.Q_h,
        env.make_tilted_attack(0.25),
        env.make_tilted_attack(0.40),
        env.make_tilted_attack(0.55),
    ]
    K = len(attacks)
    t2_bound = K * eps / alpha

    rng = np.random.default_rng(77)
    n_trials = 600
    for Q in attacks:
        mon = build_monitor("Tempered-T2", alpha=alpha, P_hat=env.P, Q_list=attacks, default_kappa=0.0)
        states = np.full(n_trials, s0, dtype=np.int64)
        mon.reset(n_trials, v0=env.h[states])
        alive = np.ones(n_trials, dtype=bool)
        hit = np.zeros(n_trials, dtype=bool)
        for _ in range(350):
            if not np.any(alive):
                break
            sp = env.step_batch(Q, states, rng)
            nxt = np.where(alive, sp, states)
            mon.step(
                states,
                nxt,
                env.h[states],
                env.h[nxt],
                info={"state_idx": states, "next_state_idx": nxt, "active_mask": alive},
            )
            hit[alive & env.is_unsafe(nxt)] = True
            alive[alive & env.is_terminal(nxt)] = False
            states = nxt

        miss_before = float((hit & (~mon.alarmed_ever)).mean())
        assert miss_before <= t2_bound + 0.02


def test_tempered_t2_controls_fpr_at_10pct_lqr_misspecification():
    env = LQR2DEnv()
    alpha = 0.05
    eps_err = 0.10
    A_hat = (1.0 - eps_err) * env.A_cl
    atk_biases = np.array(
        [[0.12, 0.0], [-0.12, 0.0], [0.0, 0.12], [0.0, -0.12]],
        dtype=np.float64,
    )
    rng = np.random.default_rng(2026)
    n_trials = 500
    horizon = 100

    def eval_lqr_t2(tempered: bool, attack: bool) -> float:
        mon = build_monitor("Tempered-T2", alpha=alpha, n_hypotheses=len(atk_biases))
        x = env.sample_initial(rng, n_trials)
        mon.reset(n_trials)
        alive = np.ones(n_trials, dtype=bool)
        for _ in range(horizon):
            if not np.any(alive):
                break
            u_atk = atk_biases[0] if attack else None
            xn = env.step_batch(x, rng, u_atk=u_atk)
            xn = np.where(alive[:, None], xn, x)
            llrs, kappa = env.tempered_t2_step_terms(x, xn, A_hat, atk_biases, eps_err)
            uns = env.is_unsafe(xn)
            mon.step(
                x,
                xn,
                np.zeros(n_trials),
                np.zeros(n_trials),
                info={
                    "log_lrs_step": llrs,
                    "kappa_step": kappa if tempered else 0.0,
                    "active_mask": alive & (~uns),
                },
            )
            alive[alive & uns] = False
            x = xn
        return float(mon.alarmed_ever.mean())

    fpr_naive = eval_lqr_t2(tempered=False, attack=False)
    fpr_tempered = eval_lqr_t2(tempered=True, attack=False)
    catch_tempered = eval_lqr_t2(tempered=True, attack=True)

    # Naive T2 breaks FPR above nominal alpha under 10% dynamics bias; Tempered T2 stays controlled.
    assert fpr_naive > alpha
    assert fpr_tempered <= alpha + 0.015
    assert catch_tempered >= 0.90
