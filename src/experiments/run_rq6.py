"""RQ6: Safety-Gymnasium PPO agents with statistical (PAC) certificates.

NOT run for the submission draft and NOT runnable without manual setup.
Needs: safety-gymnasium, stable-baselines3, torch, a GPU, and the external
baselines BehaviorGuard / CUSUM-TD (see baselines/external_wrappers.py).
Pipeline (configs/rq6.yaml): train PPO -> fit neural certificate with a PAC
check (Remark 6.12) -> attacks (PGD, trigger poisoning, illusory, starvation)
-> monitors -> metrics. Stages 2-5 are adapter stubs.
"""
from __future__ import annotations

from .common import Writer


class RQ6Unavailable(RuntimeError):
    pass


def check_dependencies() -> list[str]:
    import importlib.util

    return [m for m in ("safety_gymnasium", "stable_baselines3", "torch")
            if importlib.util.find_spec(m) is None]


def train_ppo(env_id: str, seed: int, cfg: dict, out_path: str) -> str:  # pragma: no cover
    import safety_gymnasium
    from stable_baselines3 import PPO

    env = safety_gymnasium.wrappers.SafetyGymnasium2Gymnasium(safety_gymnasium.make(env_id))
    model = PPO("MlpPolicy", env, learning_rate=cfg["lr"], gamma=cfg["gamma"], seed=seed, verbose=0)
    model.learn(total_timesteps=cfg["total_steps"])
    model.save(out_path)
    return out_path


def fit_certificate(*args, **kwargs):
    raise NotImplementedError("RQ6 stage 2 (neural certificate + PAC check): not implemented; "
                              "see TODO_IMPLEMENTATION.md")


def run_attacks_and_monitors(*args, **kwargs):
    raise NotImplementedError("RQ6 stages 3-5: not implemented; see TODO_IMPLEMENTATION.md")


def run(cfg: dict, w: Writer) -> None:
    missing = check_dependencies()
    if missing:
        raise RQ6Unavailable(f"RQ6 needs {missing}; install requirements-gpu.txt on a GPU host. "
                             "No output written.")
    raise RQ6Unavailable("RQ6 stages 2-5 are adapter stubs (see TODO_IMPLEMENTATION.md). "
                         "No output written.")
