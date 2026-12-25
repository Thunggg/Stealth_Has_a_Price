"""RQ6 scaffolding: Safety-Gymnasium PPO agents with statistical certificates.

NOT RUN for the submission draft (needs ~40 GPU hours on one 32 GB GPU).
Pipeline (each stage writes to ../results/ so tables are regenerated, never retyped):
  1. train_ppo        : PPO (stable-baselines3) on each env, 3 seeds.
  2. fit_certificate  : neural V >= 0 with V >= 1 on cost>0 states, trained on rollouts
                        to satisfy E[V(x')|x] <= V(x); PAC check on held-out rollouts
                        (scenario bound with confidence 1 - pac_beta), cf. Remark (PAC).
  3. attacks          : PGD on observations (Madry et al.), backdoor trigger (TrojDRL-style
                        poisoning at rate poison_rate), illusory attack with KL budget,
                        bet-starvation attacker reading the DAB stake.
  4. monitors         : the monitors of stealth_monitors.monitors on V(x_t), plus
                        BehaviorGuard (action-distribution drift, Yu et al. IJCAI-26) and
                        CUSUM on the critic's TD error.
  5. metrics          : pre-violation catch rate, false alarms, KL (estimated), delay.
Install: pip install safety-gymnasium stable-baselines3 torch
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def train_ppo(env_id, seed, cfg):
    import safety_gymnasium  # noqa: F401
    from stable_baselines3 import PPO
    import gymnasium as gym
    env = safety_gymnasium.wrappers.SafetyGymnasium2Gymnasium(safety_gymnasium.make(env_id))
    model = PPO("MlpPolicy", env, learning_rate=cfg["lr"], gamma=cfg["gamma"], seed=seed, verbose=0)
    model.learn(total_timesteps=cfg["total_steps"])
    path = f"ppo_{env_id}_{seed}.zip"
    model.save(path)
    return path


def fit_certificate(env_id, policy_path, cfg):
    """Train V_phi with loss = relu(E[V(x')]-V(x)) + relu(1-V(x_unsafe)) + relu(-V)
    on rollouts; return the PAC-verified violation bound eps and the decrease bound."""
    raise NotImplementedError("fill in with the learner of choice; see README")


def run_attack_and_monitors(env_id, policy_path, V, attack, monitors, alpha):
    raise NotImplementedError("see README for the protocol")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "config_rq6.json"))
    ap.add_argument("--stage", choices=["train", "certify", "attack"], required=True)
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    if a.stage == "train":
        for env_id in cfg["envs"]:
            for seed in cfg["ppo"]["seeds"]:
                print(train_ppo(env_id, seed, cfg["ppo"]))
    else:
        raise SystemExit("stages 'certify' and 'attack' are protocol stubs; see README.md")
