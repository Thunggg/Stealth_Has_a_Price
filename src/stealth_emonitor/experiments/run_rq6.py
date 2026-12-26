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
from ..methods.pac_calibrator import PACCalibrator, clopper_pearson_ucb
from .common import LOG, Writer


class RQ6Unavailable(RuntimeError):
    pass


def check_dependencies() -> list[str]:
    import importlib.util

    return [m for m in ("safety_gymnasium", "stable_baselines3", "torch")
            if importlib.util.find_spec(m) is None]


def _make_safety_env(env_id: str, seed: int = 0):
    import safety_gymnasium

    env = safety_gymnasium.wrappers.SafetyGymnasium2Gymnasium(safety_gymnasium.make(env_id))
    env.reset(seed=seed)
    return env


def train_ppo(env_id: str, seed: int, cfg: dict, out_path: str | Path) -> Path:  # pragma: no cover
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv

    os.environ.setdefault("MUJOCO_GL", "egl")
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        LOG.info("rq6 stage 1 resume checkpoint: %s", p)
        return p

    n_envs = int(cfg.get("n_envs", 8))
    fns = [lambda i=i: _make_safety_env(env_id, seed=seed * 100 + i) for i in range(n_envs)]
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
    """Fit PyTorch MLP neural certificate V_phi(s) > 0 and calibrate via PACCalibrator."""
    import torch
    import torch.nn as nn

    torch.manual_seed(seed)
    hidden = list(cfg.get("hidden", [64, 64]))
    layers: list[nn.Module] = []
    in_d = obs_dim
    for h in hidden:
        layers.extend([nn.Linear(in_d, h), nn.Tanh()])
        in_d = h
    layers.extend([nn.Linear(in_d, 1), nn.Softplus()])
    net = nn.Sequential(*layers)

    s0 = torch.tensor(np.vstack([ep["obs"][:1] for ep in train_episodes]), dtype=torch.float32)
    obs = torch.tensor(np.vstack([ep["obs"] for ep in train_episodes]), dtype=torch.float32)
    nobs = torch.tensor(np.vstack([ep["next_obs"] for ep in train_episodes]), dtype=torch.float32)
    costs = torch.tensor(np.concatenate([ep["costs"] for ep in train_episodes]), dtype=torch.float32)

    opt = torch.optim.Adam(net.parameters(), lr=float(cfg.get("lr", 1e-3)))
    epochs = int(cfg.get("epochs", 20))
    unsafe_mask = costs > 0.0
    safe_mask = ~unsafe_mask

    for _ in range(epochs):
        opt.zero_grad()
        v_s = net(obs).squeeze(-1)
        v_ns = net(nobs).squeeze(-1)
        v_0 = net(s0).squeeze(-1)
        loss_init = (v_0 ** 2).mean()
        loss_unsafe = (torch.relu(1.05 - v_s[unsafe_mask]) ** 2).mean() if unsafe_mask.any() else torch.tensor(0.0)
        loss_drift = (torch.relu(v_ns[safe_mask] - v_s[safe_mask] + 0.002) ** 2).mean() if safe_mask.any() else torch.tensor(0.0)
        loss = loss_init + 5.0 * loss_unsafe + 2.0 * loss_drift
        loss.backward()
        opt.step()

    net.eval()

    def cert_fn(x: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            t = torch.tensor(np.atleast_2d(x), dtype=torch.float32)
            out = net(t).squeeze(-1).cpu().numpy()
            return out if np.ndim(x) > 1 else float(out[0])

    def grad_fn(x: np.ndarray) -> np.ndarray:
        t = torch.tensor(np.atleast_2d(x), dtype=torch.float32, requires_grad=True)
        v = net(t).squeeze(-1).sum()
        v.backward()
        g = t.grad.detach().cpu().numpy()
        return g if np.ndim(x) > 1 else g[0]

    # PAC calibration on held-out clean episodes
    cal_diffs = []
    cal_v0 = []
    cal_unsafe = 0
    for ep in cal_episodes:
        vs = cert_fn(ep["obs"])
        vns = cert_fn(ep["next_obs"])
        cal_v0.append(float(vs[0]))
        cal_diffs.append(vns - vs)
        if np.any(ep["costs"] > 0.0):
            cal_unsafe += 1
    diffs_all = np.concatenate(cal_diffs)
    pac_beta = float(cfg.get("pac_beta", 0.01))
    cal = PACCalibrator(
        quantile=float(cfg.get("pac_quantile", 0.99)),
        delta_conf=pac_beta,
        finite_sample_adj=True,
    )
    cal_diag = cal.fit(diffs_all)
    eta_pac = float(cal_diag["eta_pac"])
    km_p99 = float(max(1e-3, np.quantile(np.maximum(-diffs_all, 0.0), 0.99)))
    cp_ucb = clopper_pearson_ucb(cal_unsafe, len(cal_episodes), delta=pac_beta)

    return {
        "net": net,
        "cert_fn": cert_fn,
        "grad_fn": grad_fn,
        "eta_pac": eta_pac,
        "eps_hat": float(np.mean(cal_v0)),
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
        UL(horizon),
        CCMix(km),
        RatioPAC(eta_pac=eta),
        RatioCUSUM(eta_pac=eta, n_cal=horizon),
        BehaviorGuard.fit(clean_acts, alpha=alpha),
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
            lat_ms: dict[str, list[float]] = {m.name: [] for m in monitors}

            for ep in range(n_episodes):
                obs, _ = env.reset(seed=seed * 10000 + ep)
                v0 = np.array([cert["cert_fn"](obs)], dtype=float)
                for m in monitors:
                    m.reset(1, v0)
                vp = v0.copy()
                active = np.array([True], dtype=bool)

                for t in range(horizon):
                    obs_in = np.asarray(obs, dtype=float)
                    kind = spec.get("kind", "nominal")
                    if kind == "pgd":
                        obs_in = pgd_obs_attack(obs_in, cert["grad_fn"], eps=spec["eps"], steps=spec["steps"])
                    elif kind == "illusory":
                        _, _, std = policy_fn(obs_in)
                        obs_in = illusory_kl_attack(obs_in, std, kl_budget=spec["kl_budget"], rng=rng)

                    act, val, _ = policy_fn(obs_in)
                    ref_act = act.copy()
                    if kind == "trigger":
                        act = trigger_action_attack(act, t, nu=spec["nu"], push_scale=spec["push_scale"], rng=rng)
                    elif kind == "starve":
                        stake_pos = bool(dab_ref is not None and dab_ref.S[0] > 0.0)
                        act = starvation_action_attack(act, stake_pos, push_bias=spec["push_bias"], rng=rng)

                    nobs, rew, term, trunc, info = env.step(act)
                    cost = float(info.get("cost", 0.0)) if isinstance(info, dict) else 0.0
                    vn = np.array([cert["cert_fn"](nobs)], dtype=float)
                    _, nval, _ = policy_fn(np.asarray(nobs, dtype=float))
                    td = abs(float(rew) + 0.99 * float(nval) * (1.0 - float(term)) - float(val))
                    step_info = {"action": act[None, :], "ref_action": ref_act[None, :], "td_error": np.array([td])}

                    for m in monitors:
                        t0 = time.perf_counter()
                        m.update(vp, vn, active, step_info)
                        lat_ms[m.name].append((time.perf_counter() - t0) * 1000.0)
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
                if viol_flags.any():
                    pre = ((al >= 0) & (al <= tau_arr) & viol_flags).sum() / float(viol_flags.sum())
                    caught_delays = (al[viol_flags & alarmed] - tau_arr[viol_flags & alarmed])
                    med_delay = float(np.median(caught_delays)) if len(caught_delays) > 0 else np.nan
                else:
                    pre = np.nan
                    med_delay = np.nan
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
                    "p50_latency_ms": float(np.percentile(lat_ms[m.name], 50)) if lat_ms[m.name] else 0.0,
                    "p99_latency_ms": float(np.percentile(lat_ms[m.name], 99)) if lat_ms[m.name] else 0.0,
                    "eta_pac": cert["eta_pac"],
                    "cp_ucb": cert["cp_ucb"],
                })
    finally:
        env.close()
    return rows


def run(cfg: dict, w: Writer) -> None:  # pragma: no cover
    missing = check_dependencies()
    if missing:
        raise RQ6Unavailable(f"RQ6 needs {missing}; install requirements-gpu.txt on a GPU host.")
    from stable_baselines3 import PPO

    rc = cfg["rq6"]
    ppo_cfg = rc["ppo"]
    cert_cfg = rc["certificate"]
    all_rows: list[dict[str, Any]] = []

    for env_id in rc["envs"]:
        for seed in ppo_cfg["seeds"]:
            seed_csv = w.dir / f"rq6_{env_id}_s{seed}.csv"
            if seed_csv.exists():
                LOG.info("rq6 resume completed seed CSV: %s", seed_csv)
                all_rows.extend(pd.read_csv(seed_csv).to_dict("records"))
                continue

            ckpt = w.dir / "checkpoints" / f"ppo_{env_id}_s{seed}.zip"
            train_ppo(env_id, seed, ppo_cfg, ckpt)
            model = PPO.load(str(ckpt))

            def policy_fn(obs: np.ndarray, m=model):
                import torch
                act, _ = m.predict(obs, deterministic=True)
                with torch.no_grad():
                    obs_t = torch.tensor(np.atleast_2d(obs), dtype=torch.float32, device=m.device)
                    val = float(m.policy.predict_values(obs_t).squeeze().cpu().item())
                    dist = m.policy.get_distribution(obs_t)
                    std = dist.distribution.stddev.squeeze().cpu().numpy()
                return np.asarray(act, dtype=float), val, np.asarray(std, dtype=float)

            def env_fn(eid=env_id):
                return _make_safety_env(eid, seed=seed)

            horizon = int(cert_cfg.get("horizon", 500))
            tr_eps = collect_rollouts(env_fn, policy_fn, int(cert_cfg.get("train_episodes", 300)), horizon, seed=seed)
            cal_eps = collect_rollouts(env_fn, policy_fn, int(cert_cfg.get("cal_episodes", 300)), horizon, seed=seed + 1000)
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

    w.csv(pd.DataFrame(all_rows), "rq6_safety_gym.csv")
