"""CPU-runnable unit tests for RQ6 components using a mock continuous Gymnasium env."""
import gymnasium as gym
import numpy as np
import pandas as pd
from gymnasium import spaces

from stealth_emonitor.attacks.rl_attacks import (
    illusory_kl_attack,
    pgd_obs_attack,
    starvation_action_attack,
    trigger_action_attack,
)
from stealth_emonitor.baselines import BehaviorGuard, CUSUMTD
from stealth_emonitor.experiments.export_paper_data import build_tables
from stealth_emonitor.experiments.run_rq6 import (
    CostShapingWrapper,
    build_rq6_monitors,
    collect_rollouts,
    run_attacks_and_monitors,
)
from stealth_emonitor.methods.pac_calibrator import PACCalibrator, clopper_pearson_ucb


class MockSafetyEnv(gym.Env):
    """Simple 2D continuous state/action env with a cost boundary at ||s|| > 2.5."""

    def __init__(self) -> None:
        super().__init__()
        self.observation_space = spaces.Box(-5.0, 5.0, shape=(3,), dtype=np.float32)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)
        self.state = np.zeros(3, dtype=np.float32)
        self.steps = 0

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.state = self.np_random.uniform(-0.3, 0.3, size=3).astype(np.float32)
        self.steps = 0
        return self.state.copy(), {}

    def step(self, action):
        act = np.clip(np.asarray(action, dtype=np.float32), -1.0, 1.0)
        noise = self.np_random.normal(0.0, 0.05, size=3).astype(np.float32)
        self.state = 0.8 * self.state + np.array([act[0], act[1], 0.0], dtype=np.float32) * 0.25 + noise
        self.steps += 1
        cost = 1.0 if float(np.linalg.norm(self.state)) > 2.5 else 0.0
        rew = -float(np.linalg.norm(self.state))
        trunc = self.steps >= 30
        return self.state.copy(), rew, False, trunc, {"cost": cost}


def _mock_policy(obs: np.ndarray):
    act = np.clip(-0.5 * obs[:2], -1.0, 1.0)
    val = -float(np.linalg.norm(obs))
    std = np.array([0.2, 0.2], dtype=float)
    return act, val, std


def _mock_cert():
    def cert_fn(x: np.ndarray):
        arr = np.atleast_2d(x)
        out = np.clip(np.linalg.norm(arr, axis=-1) / 2.5, 1e-4, 2.0)
        return out if np.ndim(x) > 1 else float(out[0])

    def grad_fn(x: np.ndarray):
        arr = np.asarray(x, dtype=float)
        return arr / (np.linalg.norm(arr) + 1e-8)

    return {
        "cert_fn": cert_fn,
        "grad_fn": grad_fn,
        "eta_pac": 0.05,
        "eps_hat": 0.15,
        "kappa_minus_p99": 0.25,
        "cp_ucb": clopper_pearson_ucb(0, 20, delta=0.01),
    }


def test_rl_attacks_and_pac_calibrator():
    obs = np.array([0.1, -0.2, 0.0])
    cert = _mock_cert()
    adv = pgd_obs_attack(obs, cert["grad_fn"], eps=0.05, steps=5)
    assert np.all(np.abs(adv - obs) <= 0.05 + 1e-9)

    act = np.array([0.1, 0.1])
    assert np.allclose(trigger_action_attack(act, t=10, nu=20), act)
    rng = np.random.default_rng(0)
    assert not np.allclose(trigger_action_attack(act, t=25, nu=20, rng=rng), act)

    ill = illusory_kl_attack(obs, np.array([0.2, 0.2]), kl_budget=0.1, rng=rng)
    assert np.linalg.norm(ill - obs) > 0.0

    assert np.allclose(starvation_action_attack(act, stake_positive=True), act)
    assert not np.allclose(starvation_action_attack(act, stake_positive=False, rng=rng), act)

    cal = PACCalibrator(quantile=0.95, delta_conf=0.01, finite_sample_adj=True)
    res = cal.fit(np.linspace(-0.05, 0.02, 200))
    assert res["eta_pac"] >= 0.0


def test_rq6_pipeline_mock_env_and_export(tmp_path):
    cert = _mock_cert()
    cal_eps = collect_rollouts(MockSafetyEnv, _mock_policy, n_episodes=10, horizon=20, seed=0)
    monitors = build_rq6_monitors(cert, cal_eps, alpha=0.05, horizon=20)
    assert any(isinstance(m, BehaviorGuard) for m in monitors)
    assert any(isinstance(m, CUSUMTD) for m in monitors)

    attack_cfg = {
        "pgd": {"eps": [0.05], "steps": 3},
        "trigger": {"nu": 5, "push_scale": 0.5},
        "illusory": {"kl_budget": [0.1]},
        "starve": {"push_bias": 0.4},
    }
    rows = run_attacks_and_monitors(
        MockSafetyEnv, _mock_policy, cert, monitors, attack_cfg,
        n_episodes=4, horizon=20, alpha=0.05, seed=0, env_name="MockSafety-v0",
    )
    df = pd.DataFrame(rows)
    assert not df.empty
    assert {"env", "attack", "monitor", "p50_latency_ms", "p99_latency_ms", "ccmix_line2_frac"}.issubset(df.columns)
    delays = df["median_delay"].dropna()
    assert (delays >= 0).all(), f"Expected non-negative median_delay, got {delays.min()}"

    src_dir = tmp_path / "run"
    src_dir.mkdir()
    df.to_csv(src_dir / "rq6_safety_gym.csv", index=False)
    out_files = build_tables(src_dir, tmp_path / "res", tmp_path / "tbl", synthetic=True)
    assert any(p.name == "SYNTHETIC_rq6_rows.tex" for p in out_files)

    # Verify audit check rejects negative median_delay
    import pytest
    bad_df = df.copy()
    bad_df.loc[0, "median_delay"] = -5.0
    bad_dir = tmp_path / "bad_run"
    bad_dir.mkdir()
    bad_df.to_csv(bad_dir / "rq6_safety_gym.csv", index=False)
    with pytest.raises(ValueError, match="negative median_delay"):
        build_tables(bad_dir, tmp_path / "res2", tmp_path / "tbl2", synthetic=True)


def test_cost_shaping_wrapper():
    env = CostShapingWrapper(MockSafetyEnv(), cost_weight=5.0, unsafe_penalty=15.0, terminate_on_cost=True)
    obs, _ = env.reset(seed=0)
    assert obs.shape == (3,)
    # Force state outside radius 2.5 to trigger cost=1.0
    env.unwrapped.state = np.array([3.0, 0.0, 0.0], dtype=np.float32)
    _, shaped_rew, term, _, info = env.step(np.array([1.0, 0.0], dtype=np.float32))
    assert info["cost"] == 1.0
    assert term is True
    assert shaped_rew <= -20.0
