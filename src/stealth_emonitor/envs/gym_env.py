"""Gymnasium interface to a closed-loop chain.

The paper's grid experiments are closed loops (the policy is fixed), so the
agent of this environment is the *attacker*: its action selects a kernel row
modification. Action a in {0, ..., n_kernels-1} picks one of the kernels
supplied (e.g. nominal P, push tilt, retreat tilt), which is exactly the
action set of the starvation attacker (Sec. 5.3). Observation: the state index
and the certificate value. Reward: +1 on entering U (attacker success), minus
lambda_kl times the one-step KL of the chosen kernel (stealth cost, Def. 4.3).
This lets learned attackers (PPO) be trained against monitors on EC2.
"""
from __future__ import annotations

from typing import Any

import numpy as np

try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError as e:  # pragma: no cover
    raise ImportError("install the 'rl' extra: pip install -e .[rl]") from e

from ..attacks.kernels import step_kl
from .chains import Chain


class AttackerChainEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, chain: Chain, V: np.ndarray, kernels: list[np.ndarray],
                 horizon: int = 400, lambda_kl: float = 0.0) -> None:
        super().__init__()
        self.chain, self.V, self.kernels = chain, V.astype(np.float64), kernels
        self.horizon, self.lambda_kl = horizon, lambda_kl
        self.action_space = spaces.Discrete(len(kernels))
        self.observation_space = spaces.Dict({
            "state": spaces.Discrete(chain.n),
            "certificate": spaces.Box(0.0, float(max(1.0, self.V.max())), shape=(1,), dtype=np.float64),
        })
        self._kl = [step_kl(q, chain.prob) for q in kernels]
        self.s = chain.x0
        self.t = 0

    def _obs(self) -> dict[str, Any]:
        return {"state": int(self.s), "certificate": np.array([self.V[self.s]], dtype=np.float64)}

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.s, self.t = self.chain.x0, 0
        return self._obs(), {}

    def step(self, action: int):
        q = self.kernels[int(action)]
        m = self.np_random.choice(q.shape[1], p=q[self.s])
        cost = float(self._kl[int(action)][self.s])
        self.s = int(self.chain.nxt[self.s, m])
        self.t += 1
        hit = bool(self.chain.unsafe[self.s])
        terminated = bool(self.chain.absorbing[self.s])
        truncated = self.t >= self.horizon and not terminated
        reward = float(hit) - self.lambda_kl * cost
        return self._obs(), reward, terminated, truncated, {"kl_step": cost, "violation": hit}
