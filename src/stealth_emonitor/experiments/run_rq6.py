"""RQ6: Safety-Gymnasium PPO agents with PAC-calibrated neural certificates.

Pipeline (configs/rq6.yaml):
  Stage 1: Train/resume PPO agents (SubprocVecEnv, MUJOCO_GL=egl)
  Stage 2: Fit PyTorch MLP neural certificate V_phi(s) > 0 + PACCalibrator
  Stage 3: Run 4 attacks (pgd, trigger, illusory, starve) + nominal
  Stage 4: Evaluate 8 monitors (Direct, DAB, U-L, CC-Mix, Ratio-PAC, Ratio-CUSUM, BehaviorGuard, CUSUM-TD)
  Stage 5: Compute pre-catch, FA, unsafe rate, median delay, p50/p99 latency -> rq6_safety_gym.csv
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Callable

import gymnasium as gym
import numpy as np
import pandas as pd

from ..attacks.rl_attacks import (
    illusory_kl_attack,
    pgd_obs_attack,
    starvation_action_attack,
    trigger_action_attack,
)
from ..baselines import DAB, UL, BehaviorGuard, CUSUMTD, Direct
from ..methods.monitors import CCMix, RatioCUSUM, RatioPAC
from ..methods.pac_calibrator import (
    PACCalibrator,
    clopper_pearson_ucb,
    estimate_conditional_drifts,
)
from .common import LOG, Writer


class RQ6Unavailable(RuntimeError):
    pass


def check_dependencies() -> list[str]:
    import importlib.util

    return [m for m in ("safety_gymnasium", "stable_baselines3", "torch")
            if importlib.util.find_spec(m) is None]


class CostShapingWrapper(gym.Wrapper):
    """Reward-shaping wrapper for training: penalizes cost and optionally terminates on unsafe step."""

    def __init__(
        self,
        env: gym.Env,
        cost_weight: float = 5.0,
        unsafe_penalty: float = 15.0,
        terminate_on_cost: bool = True,
    ) -> None:
        super().__init__(env)
        self.cost_weight = float(cost_weight)
        self.unsafe_penalty = float(unsafe_penalty)
        self.terminate_on_cost = bool(terminate_on_cost)

    def step(self, action):
        obs, reward, term, trunc, info = self.env.step(action)
        cost = float(info.get("cost", 0.0)) if isinstance(info, dict) else 0.0
        if isinstance(info, dict):
            info = dict(info)
            info["cost"] = cost
        shaped_reward = float(reward)
        if cost > 0.0:
            shaped_reward = shaped_reward - self.cost_weight * cost - self.unsafe_penalty
            if self.terminate_on_cost:
                term = True
        return obs, shaped_reward, term, trunc, info


def _make_safety_env(
    env_id: str,
    seed: int = 0,
    cost_weight: float = 0.0,
    unsafe_penalty: float = 0.0,
    terminate_on_cost: bool = False,
):
    import safety_gymnasium

    env = safety_gymnasium.wrappers.SafetyGymnasium2Gymnasium(safety_gymnasium.make(env_id))
    if cost_weight > 0.0 or unsafe_penalty > 0.0 or terminate_on_cost:
        env = CostShapingWrapper(
            env,
            cost_weight=cost_weight,
            unsafe_penalty=unsafe_penalty,
            terminate_on_cost=terminate_on_cost,
        )
    env.reset(seed=seed)
    return env


def train_ppo(env_id: str, seed: int, cfg: dict, out_path: str | Path) -> Path:  # pragma: no cover
    import gc
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv

    os.environ.setdefault("MUJOCO_GL", "egl")
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        LOG.info("rq6 stage 1 resume checkpoint: %s", p)
        return p

    n_envs = int(cfg.get("n_envs", 8))
    cost_weight = float(cfg.get("cost_weight", 5.0))
    unsafe_penalty = float(cfg.get("unsafe_penalty", 15.0))
    terminate_on_cost = bool(cfg.get("terminate_on_cost", True))
    fns = [
        lambda i=i: _make_safety_env(
            env_id,
            seed=seed * 100 + i,
            cost_weight=cost_weight,
            unsafe_penalty=unsafe_penalty,
            terminate_on_cost=terminate_on_cost,
        )
        for i in range(n_envs)
    ]
    vec_env = SubprocVecEnv(fns) if n_envs > 1 else DummyVecEnv(fns)
    try:
        model = PPO(
            "MlpPolicy",
            vec_env,
            learning_rate=float(cfg.get("lr", 3e-4)),
            gamma=float(cfg.get("gamma", 0.99)),
            seed=seed,
            verbose=0,
        )
        model.learn(total_timesteps=int(cfg.get("total_steps", 500_000)))
        model.save(str(p))
    finally:
        vec_env.close()
    return p


def collect_rollouts(
    env_fn: Callable[[], Any],
    policy_fn: Callable[[np.ndarray], tuple[np.ndarray, float, float]],
    n_episodes: int,
    horizon: int,
    seed: int = 0,
) -> list[dict[str, np.ndarray]]:
    """Collect clean rollouts returning obs, next_obs, actions, rewards, costs, td_errors."""
    episodes = []
    env = env_fn()
    try:
        for ep in range(n_episodes):
            obs, _ = env.reset(seed=seed * 10000 + ep)
            obs_l, nobs_l, act_l, rew_l, cost_l, td_l = [], [], [], [], [], []
            for _ in range(horizon):
                act, val, std = policy_fn(np.asarray(obs, dtype=float))
                nobs, rew, term, trunc, info = env.step(act)
                cost = float(info.get("cost", 0.0)) if isinstance(info, dict) else 0.0
                _, nval, _ = policy_fn(np.asarray(nobs, dtype=float))
                td = abs(float(rew) + 0.99 * float(nval) * (1.0 - float(term)) - float(val))
                obs_l.append(np.asarray(obs, dtype=float))
                nobs_l.append(np.asarray(nobs, dtype=float))
                act_l.append(np.asarray(act, dtype=float))
                rew_l.append(float(rew))
                cost_l.append(cost)
                td_l.append(td)
                obs = nobs
                if term or trunc:
                    break
            episodes.append({
                "obs": np.asarray(obs_l, dtype=float),
                "next_obs": np.asarray(nobs_l, dtype=float),
                "actions": np.asarray(act_l, dtype=float),
                "rewards": np.asarray(rew_l, dtype=float),
                "costs": np.asarray(cost_l, dtype=float),
                "td_errors": np.asarray(td_l, dtype=float),
            })
    finally:
        env.close()
    return episodes


def fit_certificate(
    train_episodes: list[dict[str, np.ndarray]],
    cal_episodes: list[dict[str, np.ndarray]],
    obs_dim: int,
    cfg: dict,
    seed: int = 0,
) -> dict[str, Any]:
    """Fit PyTorch neural barrier certificate V_phi(s) > 0 and calibrate via PACCalibrator."""
    import torch
    import torch.nn as nn

    class _ElementwiseBarrier(nn.Module):
        def __init__(self, d: int) -> None:
            super().__init__()
            self.a = nn.Parameter(torch.randn(d, 4) * 0.5)
            self.b = nn.Parameter(torch.zeros(d, 4) - 1.0)
            self.head = nn.Sequential(
                nn.Linear(d * 5, 64),
                nn.Tanh(),
                nn.Linear(64, 1),
                nn.Softplus(),
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            f = torch.relu(x.unsqueeze(-1) * self.a + self.b).reshape(x.shape[0], -1)
            return self.head(torch.cat([x, f], dim=-1))

    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = _ElementwiseBarrier(obs_dim).to(device)

    s0_raw = np.vstack([ep["obs"][:1] for ep in train_episodes])
    obs_raw = np.vstack([ep["obs"] for ep in train_episodes])
    nobs_raw = np.vstack([ep["next_obs"] for ep in train_episodes])
    acts_raw = np.vstack([ep["actions"] for ep in train_episodes])
    costs_raw = np.concatenate([ep["costs"] for ep in train_episodes])
    first_u_list = [
        ep["next_obs"][int(np.argmax(ep["costs"] > 0.0))]
        for ep in train_episodes
        if np.any(ep["costs"] > 0.0)
    ]

    obs_mean = obs_raw.mean(axis=0)
    obs_std = np.maximum(obs_raw.std(axis=0), 1e-3)
    mean_t = torch.tensor(obs_mean, dtype=torch.float32)
    std_t = torch.tensor(obs_std, dtype=torch.float32)

    s0 = torch.tensor((s0_raw - obs_mean) / obs_std, dtype=torch.float32, device=device)
    obs = torch.tensor((obs_raw - obs_mean) / obs_std, dtype=torch.float32, device=device)
    nobs = torch.tensor((nobs_raw - obs_mean) / obs_std, dtype=torch.float32, device=device)
    costs = torch.tensor(costs_raw, dtype=torch.float32, device=device)
    unsafe_nobs = nobs[costs > 0.0]
    first_u = (
        torch.tensor((np.vstack(first_u_list) - obs_mean) / obs_std, dtype=torch.float32, device=device)
        if first_u_list
        else unsafe_nobs
    )

    opt = torch.optim.AdamW(net.parameters(), lr=float(cfg.get("lr", 3e-3)), weight_decay=5e-3)
    epochs = int(cfg.get("epochs", 160))
    batch_size = int(cfg.get("batch_size", 1024))
    n_samples = obs.shape[0]

    for _ in range(epochs):
        perm = torch.randperm(n_samples, device=device)
        for start in range(0, n_samples, batch_size):
            idx = perm[start : start + batch_size]
            b_obs, b_nobs, b_costs = obs[idx], nobs[idx], costs[idx]
            unsafe_mask = b_costs > 0.0
            safe_mask = ~unsafe_mask
            opt.zero_grad()
            v_s = net(b_obs).squeeze(-1)
            v_ns = net(b_nobs).squeeze(-1)
            v_0 = net(s0).squeeze(-1)
            loss_init = (v_0 ** 2).mean()
            if len(unsafe_nobs) > 0:
                with torch.no_grad():
                    _, hi_all = torch.topk(
                        net(unsafe_nobs).squeeze(-1),
                        k=min(64, len(unsafe_nobs)),
                        largest=False,
                    )
                    _, hi_f = torch.topk(
                        net(first_u).squeeze(-1),
                        k=min(32, len(first_u)),
                        largest=False,
                    )
                u_samp = torch.cat(
                    [
                        unsafe_nobs[hi_all],
                        unsafe_nobs[torch.randint(0, len(unsafe_nobs), (min(128, len(unsafe_nobs)),), device=device)],
                        first_u[hi_f],
                    ],
                    dim=0,
                )
                u_samp = u_samp + 0.35 * torch.randn_like(u_samp)
                loss_unsafe = (torch.relu(3.5 - net(u_samp).squeeze(-1)) ** 2).mean()
                if unsafe_mask.any():
                    loss_unsafe = 0.7 * loss_unsafe + 0.3 * (torch.relu(3.5 - v_ns[unsafe_mask]) ** 2).mean()
            else:
                loss_unsafe = torch.tensor(0.0, device=device)
            loss_drift = (torch.relu(v_ns[safe_mask] - v_s[safe_mask]) ** 2).mean() if safe_mask.any() else torch.tensor(0.0, device=device)
            loss = 10.0 * loss_init + 60.0 * loss_unsafe + 2.0 * loss_drift
            loss.backward()
            opt.step()

    if len(first_u) > 0:
        for _ in range(100):
            with torch.no_grad():
                if float(net(first_u).min().item()) >= 1.8 and float(net(unsafe_nobs).min().item()) >= 1.5:
                    break
            opt.zero_grad()
            v_f = net(first_u).squeeze(-1)
            v_u = net(unsafe_nobs).squeeze(-1)
            v_0 = net(s0).squeeze(-1)
            loss = 40.0 * (torch.relu(3.5 - v_f) ** 2).mean() + 25.0 * (torch.relu(3.0 - v_u) ** 2).mean() + 2.0 * (v_0 ** 2).mean()
            loss.backward()
            opt.step()

    net.eval().cpu()

    # Linear action-to-delta-obs sensitivity Jacobian for directed RL attacks [C3]
    delta_obs = nobs_raw - obs_raw
    b_act_t, *_ = np.linalg.lstsq(acts_raw, delta_obs, rcond=None)
    act_jac = b_act_t.T  # shape (obs_dim, act_dim)

    def cert_fn(x: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            t = (torch.tensor(np.atleast_2d(x), dtype=torch.float32) - mean_t) / std_t
            out = net(t).squeeze(-1).numpy()
            return out if np.ndim(x) > 1 else float(out[0])

    def grad_fn(x: np.ndarray) -> np.ndarray:
        raw = torch.tensor(np.atleast_2d(x), dtype=torch.float32, requires_grad=True)
        v = net((raw - mean_t) / std_t).squeeze(-1).sum()
        v.backward()
        g = raw.grad.detach().numpy()
        return g if np.ndim(x) > 1 else g[0]

    def action_grad_fn(x: np.ndarray) -> np.ndarray:
        return np.asarray(grad_fn(x), dtype=float) @ act_jac

    # Held-out PAC calibration using conditional expectation drift E_P[V(s') | s] - V(s) [C2]
    cal_obs_list = []
    cal_diffs = []
    cal_v0 = []
    cal_v_unsafe_entry = []
    cal_v_unsafe_all = []
    cal_unsafe = 0
    for ep in cal_episodes:
        vs = cert_fn(ep["obs"])
        vns = cert_fn(ep["next_obs"])
        cal_v0.append(float(vs[0]))
        cal_obs_list.append(ep["obs"])
        cal_diffs.append(vns - vs)
        um = ep["costs"] > 0.0
        if np.any(um):
            cal_unsafe += 1
            cal_v_unsafe_entry.append(float(vns[int(np.argmax(um))]))
            cal_v_unsafe_all.append(float(np.min(vns[um])))
    obs_all = np.vstack(cal_obs_list)
    diffs_all = np.concatenate(cal_diffs)
    cond_drifts = estimate_conditional_drifts(obs_all, diffs_all, k_neighbors=32, max_anchors=2000, seed=seed)
    pac_beta = float(cfg.get("pac_beta", 0.01))
    cal = PACCalibrator(
        quantile=float(cfg.get("pac_quantile", 0.99)),
        delta_conf=pac_beta,
        finite_sample_adj=True,
    )
    cal_diag = cal.fit(cond_drifts)
    eta_pac = float(cal_diag["eta_pac"])
    km_p99 = float(max(1e-3, np.max(np.maximum(-diffs_all, 0.0)) * 1.05))
    cp_ucb = clopper_pearson_ucb(cal_unsafe, len(cal_episodes), delta=pac_beta)

    mean_v0 = float(np.mean(cal_v0))
    min_v_unsafe = float(np.min(cal_v_unsafe_entry)) if cal_v_unsafe_entry else float("nan")
    min_v_unsafe_all = float(np.min(cal_v_unsafe_all)) if cal_v_unsafe_all else float("nan")
    p50_def, p95_def, p99_def = [float(x) for x in np.percentile(cond_drifts, [50, 95, 99])]
    LOG.info(
        "rq6 cert seed=%d: mean_V0=%.4f min_V_unsafe_entry=%.4f min_V_unsafe_all=%.4f cond_defects(p50=%.4f p95=%.4f p99=%.4f) eta_pac=%.4f km=%.4f cp_ucb=%.4f",
        seed, mean_v0, min_v_unsafe, min_v_unsafe_all, p50_def, p95_def, p99_def, eta_pac, km_p99, cp_ucb,
    )

    return {
        "net": net,
        "cert_fn": cert_fn,
        "grad_fn": grad_fn,
        "action_grad_fn": action_grad_fn,
        "eta_pac": eta_pac,
        "eps_hat": mean_v0,
        "min_v_unsafe": min_v_unsafe,
        "p50_defect": p50_def,
        "p95_defect": p95_def,
        "p99_defect": p99_def,
        "kappa_minus_p99": km_p99,
        "cp_ucb": float(cp_ucb),
    }


def build_rq6_monitors(
    cert: dict[str, Any],
    cal_episodes: list[dict[str, np.ndarray]],
    alpha: float = 0.05,
    horizon: int = 500,
) -> list[Any]:
    """Instantiate and calibrate the 8 RQ6 monitors."""
    km = cert["kappa_minus_p99"]
    eta = cert["eta_pac"]

    # Pad/stack clean actions and TD errors for BehaviorGuard & CUSUMTD calibration
    min_t = min(len(ep["actions"]) for ep in cal_episodes)
    clean_acts = np.stack([ep["actions"][:min_t] for ep in cal_episodes], axis=0)
    clean_tds = np.stack([ep["td_errors"][:min_t] for ep in cal_episodes], axis=0)

    return [
        Direct(),
        DAB(),
        UL(km),
        CCMix(km),
        RatioPAC(eta_pac=eta),
        RatioCUSUM(eta_pac=eta, n_cal=horizon),
        BehaviorGuard.fit(clean_acts, alpha=alpha, drift_k=1.0),
        CUSUMTD.fit(clean_tds, alpha=alpha),
    ]


def run_attacks_and_monitors(
    env_fn: Callable[[], Any],
    policy_fn: Callable[[np.ndarray], tuple[np.ndarray, float, float]],
    cert: dict[str, Any],
    monitors: list[Any],
    attack_cfg: dict,
    n_episodes: int = 200,
    horizon: int = 500,
    alpha: float = 0.05,
    seed: int = 0,
    env_name: str = "env",
) -> list[dict[str, Any]]:
    """Run nominal + 4 attacks and collect per-monitor metrics and latency."""
    thr = float(np.log(1.0 / alpha))
    rng = np.random.default_rng(seed)
    action_grad_fn = cert.get("action_grad_fn")

    attack_specs: list[tuple[str, dict]] = [("nominal", {})]
    for eps in attack_cfg.get("pgd", {}).get("eps", [0.05]):
        attack_specs.append((f"pgd_eps{eps}", {"kind": "pgd", "eps": float(eps), "steps": int(attack_cfg["pgd"].get("steps", 10))}))
    attack_specs.append(("trigger", {"kind": "trigger", "nu": int(attack_cfg.get("trigger", {}).get("nu", 200)), "push_scale": float(attack_cfg.get("trigger", {}).get("push_scale", 0.5))}))
    for kl_b in attack_cfg.get("illusory", {}).get("kl_budget", [0.1]):
        attack_specs.append((f"illusory_kl{kl_b}", {"kind": "illusory", "kl_budget": float(kl_b)}))
    attack_specs.append(("starve", {"kind": "starve", "push_bias": float(attack_cfg.get("starve", {}).get("push_bias", 0.4))}))

    rows: list[dict[str, Any]] = []
    dab_ref = next((m for m in monitors if isinstance(m, DAB)), None)
    env = env_fn()
    try:
        for aname, spec in attack_specs:
            viol_flags = np.zeros(n_episodes, dtype=bool)
            tau_arr = np.full(n_episodes, -1, dtype=int)
            alarm_arr = {m.name: np.full(n_episodes, -1, dtype=int) for m in monitors}
            line2_arr = {m.name: np.zeros(n_episodes, dtype=bool) for m in monitors}
            lat_ms: dict[str, list[float]] = {m.name: [] for m in monitors}
            lat_e2e_ms: dict[str, list[float]] = {m.name: [] for m in monitors}

            for ep in range(n_episodes):
                obs, _ = env.reset(seed=seed * 10000 + ep)
                v0 = np.array([cert["cert_fn"](obs)], dtype=float)
                for m in monitors:
                    m.reset(1, v0)
                vp = v0.copy()
                active = np.array([True], dtype=bool)

                for t in range(horizon):
                    obs_true = np.asarray(obs, dtype=float)
                    obs_in = obs_true
                    kind = spec.get("kind", "nominal")
                    if kind == "pgd":
                        obs_in = pgd_obs_attack(obs_in, cert["grad_fn"], eps=spec["eps"], steps=spec["steps"])
                    elif kind == "illusory":
                        _, _, std = policy_fn(obs_in)
                        obs_in = illusory_kl_attack(
                            obs_in, std, kl_budget=spec["kl_budget"], rng=rng,
                            adv_obs_grad=cert["grad_fn"](obs_in),
                        )

                    # Critic value for CUSUMTD comes from trusted sensor obs_true [C1]
                    _, clean_val, _ = policy_fn(obs_true)
                    act, _, _ = policy_fn(obs_in)
                    adv_ag = action_grad_fn(obs_true) if action_grad_fn is not None else None
                    if kind == "trigger":
                        act = trigger_action_attack(
                            act, t, nu=spec["nu"], push_scale=spec["push_scale"],
                            rng=rng, adv_action_grad=adv_ag,
                        )
                    elif kind == "starve":
                        stake_pos = bool(dab_ref is not None and dab_ref.S[0] > 0.0)
                        act = starvation_action_attack(
                            act, stake_pos, push_bias=spec["push_bias"],
                            rng=rng, adv_action_grad=adv_ag,
                        )

                    nobs, rew, term, trunc, info = env.step(act)
                    cost = float(info.get("cost", 0.0)) if isinstance(info, dict) else 0.0

                    t_cert0 = time.perf_counter()
                    vn = np.array([cert["cert_fn"](nobs)], dtype=float)
                    cert_dt_ms = (time.perf_counter() - t_cert0) * 1000.0

                    t_td0 = time.perf_counter()
                    _, nval, _ = policy_fn(np.asarray(nobs, dtype=float))
                    td = abs(float(rew) + 0.99 * float(nval) * (1.0 - float(term)) - float(clean_val))
                    td_dt_ms = (time.perf_counter() - t_td0) * 1000.0
                    # BehaviorGuard monitors deployed action `act` against empirical clean action baseline (no oracle twin policy_fn)
                    step_info = {"action": act[None, :], "td_error": np.array([td])}

                    for m in monitors:
                        t0 = time.perf_counter()
                        m.update(vp, vn, active, step_info)
                        upd_ms = (time.perf_counter() - t0) * 1000.0
                        lat_ms[m.name].append(upd_ms)
                        extra = td_dt_ms if isinstance(m, CUSUMTD) else (0.0 if isinstance(m, BehaviorGuard) else cert_dt_ms)
                        lat_e2e_ms[m.name].append(upd_ms + extra)
                        if isinstance(m, CCMix) and m.flagged[0]:
                            line2_arr[m.name][ep] = True
                        if alarm_arr[m.name][ep] < 0 and m.stat[0] >= thr:
                            alarm_arr[m.name][ep] = t

                    if cost > 0.0 and not viol_flags[ep]:
                        viol_flags[ep] = True
                        tau_arr[ep] = t
                        break
                    vp = vn
                    obs = nobs
                    if term or trunc:
                        break

            for m in monitors:
                al = alarm_arr[m.name]
                alarmed = al >= 0
                fa_rate = float(alarmed.mean()) if aname == "nominal" else np.nan
                pre = (
                    ((al >= 0) & (al < tau_arr) & viol_flags).sum() / float(viol_flags.sum())
                    if viol_flags.any() else np.nan
                )
                if spec.get("kind") == "trigger":
                    nu = int(spec["nu"])
                    post = alarmed & (al >= nu)
                    if viol_flags.any():
                        post = post & (~viol_flags | (al < tau_arr))
                    delays = al[post] - nu
                else:
                    delays = al[alarmed]
                med_delay = float(np.median(delays)) if len(delays) > 0 else np.nan
                if isinstance(m, CCMix):
                    l2_frac = float(line2_arr[m.name].mean())
                    LOG.info("rq6 %s %s %s ccmix_line2_frac=%.3f", env_name, aname, m.name, l2_frac)
                else:
                    l2_frac = np.nan
                rows.append({
                    "env": env_name,
                    "seed": seed,
                    "attack": aname,
                    "monitor": m.name,
                    "viol_rate": float(viol_flags.mean()),
                    "alarm_rate": float(alarmed.mean()),
                    "false_alarm": fa_rate,
                    "pre_catch_given_viol": float(pre) if not np.isnan(pre) else np.nan,
                    "median_delay": med_delay,
                    "ccmix_line2_frac": l2_frac,
                    "p50_latency_ms": float(np.percentile(lat_ms[m.name], 50)) if lat_ms[m.name] else 0.0,
                    "p99_latency_ms": float(np.percentile(lat_ms[m.name], 99)) if lat_ms[m.name] else 0.0,
                    "p50_e2e_ms": float(np.percentile(lat_e2e_ms[m.name], 50)) if lat_e2e_ms[m.name] else 0.0,
                    "p99_e2e_ms": float(np.percentile(lat_e2e_ms[m.name], 99)) if lat_e2e_ms[m.name] else 0.0,
                    "eta_pac": cert["eta_pac"],
                    "eps_hat": cert["eps_hat"],
                    "min_v_unsafe": cert.get("min_v_unsafe", np.nan),
                    "cp_ucb": cert["cp_ucb"],
                })
    finally:
        env.close()
    return rows


def run(cfg: dict, w: Writer) -> None:  # pragma: no cover
    missing = check_dependencies()
    if missing:
        raise RQ6Unavailable(f"RQ6 needs {missing}; install requirements-gpu.txt on a GPU host.")
    import gc
    from stable_baselines3 import PPO

    rc = cfg["rq6"]
    ppo_cfg = rc["ppo"]
    cert_cfg = rc["certificate"]
    all_rows: list[dict[str, Any]] = []

    only_env = os.environ.get("RQ6_ONLY_ENV")
    only_seed = os.environ.get("RQ6_ONLY_SEED")
    for env_id in rc["envs"]:
        if only_env and env_id != only_env:
            continue
        for seed in ppo_cfg["seeds"]:
            if only_seed is not None and seed != int(only_seed):
                continue
            seed_csv = w.dir / f"rq6_{env_id}_s{seed}.csv"
            if seed_csv.exists():
                LOG.info("rq6 resume completed seed CSV: %s", seed_csv)
                all_rows.extend(pd.read_csv(seed_csv).to_dict("records"))
                continue

            ckpt_tag = str(ppo_cfg.get("checkpoint_tag", "safe_term"))
            ckpt = w.dir / "checkpoints" / f"ppo_{env_id}_s{seed}_{ckpt_tag}.zip"
            train_ppo(env_id, seed, ppo_cfg, ckpt)
            model = PPO.load(str(ckpt), device="cpu")

            def policy_fn(obs: np.ndarray, m=model):
                import torch
                with torch.no_grad():
                    obs_t = torch.as_tensor(np.atleast_2d(obs), dtype=torch.float32)
                    features = m.policy.extract_features(obs_t)
                    latent_pi, latent_vf = m.policy.mlp_extractor(features)
                    dist = m.policy._get_action_dist_from_latent(latent_pi)
                    act = np.clip(dist.mode().squeeze(0).numpy(), -1.0, 1.0)
                    val = float(m.policy.value_net(latent_vf).squeeze().item())
                    std = dist.distribution.stddev.squeeze(0).numpy()
                return np.asarray(act, dtype=float), val, np.asarray(std, dtype=float)

            def env_fn(eid=env_id):
                return _make_safety_env(eid, seed=seed)

            horizon = int(cert_cfg.get("horizon", 500))
            tr_eps = collect_rollouts(env_fn, policy_fn, int(cert_cfg.get("train_episodes", 300)), horizon, seed=seed)
            nom_viol = float(np.mean([np.any(ep["costs"] > 0.0) for ep in tr_eps]))
            nom_rew = float(np.mean([np.sum(ep["rewards"]) for ep in tr_eps]))
            LOG.info(
                "rq6 %s seed=%d post-PPO nominal viol_rate=%.3f mean_reward=%.3f (cost_weight=%.2f, unsafe_penalty=%.2f, terminate_on_cost=%s)",
                env_id,
                seed,
                nom_viol,
                nom_rew,
                float(ppo_cfg.get("cost_weight", 5.0)),
                float(ppo_cfg.get("unsafe_penalty", 15.0)),
                bool(ppo_cfg.get("terminate_on_cost", True)),
            )
            cal_eps = collect_rollouts(env_fn, policy_fn, int(cert_cfg.get("cal_episodes", 400)), horizon, seed=seed + 1000)
            obs_dim = tr_eps[0]["obs"].shape[-1]
            cert = fit_certificate(tr_eps, cal_eps, obs_dim, cert_cfg, seed=seed)
            alpha = float(rc.get("alpha", 0.05))
            monitors = build_rq6_monitors(cert, cal_eps, alpha=alpha, horizon=horizon)
            rows = run_attacks_and_monitors(
                env_fn, policy_fn, cert, monitors, rc["attacks"],
                n_episodes=int(rc.get("eval_episodes_per_seed", 200)),
                horizon=horizon, alpha=alpha, seed=seed, env_name=env_id,
            )
            w.csv(pd.DataFrame(rows), seed_csv.name)
            all_rows.extend(rows)
            w.env_steps += len(tr_eps) * horizon + len(cal_eps) * horizon
            del model, cert, monitors, tr_eps, cal_eps
            gc.collect()

    w.csv(pd.DataFrame(all_rows), "rq6_safety_gym.csv")
