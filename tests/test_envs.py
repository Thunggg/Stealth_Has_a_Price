"""Gymnasium interface of the attacker MDP (RQ6 RL attackers use it)."""
from gymnasium.utils.env_checker import check_env

from stealth_emonitor.attacks.kernels import h_transform, tilt
from stealth_emonitor.envs.gym_env import AttackerChainEnv


def make(nav, lam=0.0):
    ch, h = nav
    return AttackerChainEnv(ch, h, [ch.prob, h_transform(ch, h), tilt(ch, h, 4.0)], horizon=50, lambda_kl=lam)


def test_check_env(nav):
    check_env(make(nav), skip_render_check=True)


def test_nominal_action_costs_nothing(nav):
    env = make(nav, lam=1.0)
    env.reset(seed=0)
    total = 0.0
    for _ in range(50):
        _, r, term, trunc, info = env.step(0)
        assert info["kl_step"] == 0.0
        total += r
        if term or trunc:
            break
    assert total in (0.0, 1.0)


def test_seeded_reset_reproducible(nav):
    def roll(seed):
        env = make(nav)
        env.reset(seed=seed)
        return [env.step(1)[0]["state"] for _ in range(20)]
    assert roll(3) == roll(3)
