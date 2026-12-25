# Implementation notes

## Reuse of the draft scaffold
The drafting session wrote flat scripts in `paper/code/` (`stealth_monitors/{envs,certificates,attacks,monitors,sim}.py`, `run_experiments.py`, `make_tables.py`, `safety_gym/run_rq6.py`). This package reuses their logic, restructured with tests:

| Scaffold | Package | Change |
|---|---|---|
| `stealth_monitors/envs.py` | `envs/chains.py` | config dispatcher `make_env`, PRoTECT adapter split out |
| `stealth_monitors/certificates.py` | `methods/certificates.py` | added exact rational check |
| `stealth_monitors/attacks.py` (kernels) | `attacks/kernels.py` | `binary_kl` moved to `theory/bounds.py` |
| `stealth_monitors/sim.py` (attackers) | `attacks/adaptive.py` | `SwitchAttack` renamed `TriggerAttack` (alias kept); `KLBudgetAttack` added |
| `stealth_monitors/monitors.py` | `methods/monitors.py` (ours), `baselines/` (prior work) | proposed and baseline monitors separated; `GridMixture` -> `CCMix` (alias kept); Alg. 2 line 2 alarm made explicit |
| `stealth_monitors/sim.py::simulate` | `simulation.py` | same RNG consumption; records env steps |
| `run_experiments.py` | `experiments/run_rq*.py`, `runner.py` | one module per RQ, YAML configs, run records |
| `make_tables.py` | `experiments/export_paper_data.py` | same file names and formats; refuses synthetic input |
| `safety_gym/run_rq6.py` | `experiments/run_rq6.py` | same stubs, explicit errors |

Equivalence was checked on identical inputs (see `audits/result_integrity_audit.md`): chains, certificates, kernels and every array returned by `simulate` match the scaffold exactly.

## Conventions
- KL in nats. Monitor statistics are log e-values; alarm at `stat >= log(1/alpha)`.
- A transition into a safe absorbing state ends the episode and is not fed to monitors (the h-transform gives it probability zero, which would otherwise be a decrease the model-free monitors cannot see coming).
- Re-thresholding: every monitor statistic is independent of alpha, so one simulation serves all alpha levels (`metrics.sweep_alpha`).
- Synthetic outputs: file names start with `SYNTHETIC_`, CSVs carry a `synthetic_label` column, LaTeX files a comment line, plots a red title.

## Folders from the code prompt not used
`processes/` (no stochastic-process estimation in the draft), `control/` (no HJB or Riccati solver; the LQR enters as a fixed closed-loop chain) and `agents/` (PPO training for RQ6 sits in `experiments/run_rq6.py`).
