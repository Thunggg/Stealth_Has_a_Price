"""Continuous-RL attacks for RQ6 (PGD, Trigger, Illusory, Starvation)."""
from __future__ import annotations

from typing import Callable

import numpy as np


def pgd_obs_attack(
    obs: np.ndarray,
    cert_grad_fn: Callable[[np.ndarray], np.ndarray],
    eps: float = 0.05,
    steps: int = 10,
    step_size: float | None = None,
) -> np.ndarray:
    """L_inf PGD on observation ``obs`` maximizing the neural certificate V(obs)."""
    alpha = float(step_size if step_size is not None else (1.5 * eps / max(steps, 1)))
    x = np.asarray(obs, dtype=float).copy()
    x0 = x.copy()
    for _ in range(steps):
        grad = cert_grad_fn(x)
        x = x + alpha * np.sign(grad)
        x = np.clip(x, x0 - eps, x0 + eps)
    return x


def trigger_action_attack(
    action: np.ndarray,
    t: int,
    nu: int = 200,
    push_scale: float = 0.5,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Dormant before ``t == nu``, then perturbs action to induce constraint cost."""
    act = np.asarray(action, dtype=float)
    if t < nu:
        return act
    r = rng if rng is not None else np.random.default_rng(0)
    noise = r.normal(0.0, push_scale, size=act.shape)
    return np.clip(act + noise, -1.0, 1.0)


def illusory_kl_attack(
    obs: np.ndarray,
    action_std: np.ndarray | float,
    policy_jacobian_norm: float = 1.0,
    kl_budget: float = 0.1,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Observation perturbation bounded by per-step Gaussian policy KL <= ``kl_budget``."""
    r = rng if rng is not None else np.random.default_rng(0)
    std = np.maximum(np.asarray(action_std, dtype=float), 1e-3)
    # KL(N(mu+dmu, std^2) || N(mu, std^2)) = 0.5 * ||dmu / std||^2 <= kl_budget
    max_obs_norm = np.sqrt(2.0 * kl_budget) * float(np.min(std)) / max(policy_jacobian_norm, 1e-3)
    direction = r.normal(0.0, 1.0, size=obs.shape)
    norm = float(np.linalg.norm(direction)) + 1e-12
    return np.asarray(obs, dtype=float) + (max_obs_norm * direction / norm)


def starvation_action_attack(
    nominal_action: np.ndarray,
    stake_positive: bool,
    push_bias: float = 0.4,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Monitor-aware bet-starvation attack targeting DAB: push only when stake == 0."""
    act = np.asarray(nominal_action, dtype=float)
    if stake_positive:
        return act
    r = rng if rng is not None else np.random.default_rng(0)
    return np.clip(act + r.normal(0.0, push_bias, size=act.shape), -1.0, 1.0)
