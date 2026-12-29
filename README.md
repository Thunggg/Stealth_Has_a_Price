# Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers

> No paper-level experimental results are claimed by this repository unless real benchmark outputs are generated and their provenance is recorded.

> This repository does not automatically download datasets or run paper-level experiments. Real experiments are intended to be executed on EC2 after the required datasets, benchmarks, models, and credentials are manually provisioned.

Anonymous artifact for the ISSTA 2027 submission. Package: `stealth_emonitor`.

A supermartingale certificate V bounds the probability eps = V(x0) of ever entering an unsafe set. This code computes the KL price that any attacker pays to raise that probability (stealth budget, Doob h-transform), implements certificate-calibrated e-monitors (CC-Mix, fixed-lambda product, LR-Mix, SR/CUSUM e-detectors), the baselines they are compared with (Direct, DAB, U-L, T-L), adaptive monitor-aware attackers (bet starvation, triggers), numerical checks of every theorem, and the pipeline that writes every table and data figure of the paper.

## Dual use and purpose of the attack code
The attacks here (h-transform, tilts, bet starvation, triggers) show how a monitor-aware adversary can blind existing certificate monitors. They are included to evaluate defences and to show which monitors resist them. They run only on local simulators (finite Markov chains built in this package); nothing connects to real control systems, robots or third-party services. The draft discusses this risk in its ethics section: the results tell defenders which monitor designs fail and why, and the code gives no capability against a system the user does not already simulate.

## Paper to code
| Paper | Code |
|---|---|
| Threat model (Sec. 3) | `src/stealth_emonitor/threat_model.py`, `configs/default.yaml::threat_model` |
| Def. 4.1 certificate, Assumption 2 | `methods/certificates.py` |
| Alg. 1 stealth budget map, Eq. 1 h-transform | `methods/stealth_budget.py`, `attacks/kernels.py` |
| Alg. 2 CC-Mix, Eqs. 2-3; LR-Mix; e-detectors | `methods/monitors.py` |
| Attacks (Sec. 5.3) | `attacks/kernels.py`, `attacks/adaptive.py` |
| Baselines (Sec. 7.1) | `baselines/` |
| Lemma 6.1 to Prop. 6.11 | `theory/bounds.py` (closed forms), `theory/checks.py` (numerical checks) |
| Benchmarks (App. B) | `envs/chains.py`, Gymnasium env `envs/gym_env.py` |
| Metrics | `metrics/` |
| RQ1-RQ6 | `experiments/run_rq*.py`, `configs/rq*.yaml` |
| Tables and PGFPlots data | `experiments/export_paper_data.py` |
Full mapping: `audits/paper_to_code_traceability.csv`; per table and figure: `docs/paper_figure_mapping.md`.

## Install
Two environments are separated so exact CPU experiments and GPU Safety-Gymnasium runs do not conflict:

- **CPU benchmarks (RQ1--RQ5, RQ2b, LQR2D, RQ3-Ext) — Python >= 3.11:**
```bash
python -m venv .venv && . .venv/bin/activate
pip install -e .[dev]          # numpy, scipy, pandas, pyyaml, matplotlib, gymnasium, pytest, ruff, mypy
```
- **GPU Safety-Gymnasium scaling diagnostic (RQ6) — Python 3.10 + CUDA + MuJoCo EGL:**
```bash
python3.10 -m venv .venv_rq6 && . .venv_rq6/bin/activate
pip install -r requirements-rq6.txt
pip install --no-deps -e .
```

## Quick start (synthetic smoke test, about 10 s)
```
python scripts/run_synthetic_demo.py --config configs/synthetic_demo.yaml
python -m stealth_emonitor theory-checks
```
The demo runs all RQ1-RQ5 drivers on small chains (Nav 11x11, Nav 7^3, LQR with 201 cells, few trajectories) and writes `outputs/synthetic_demo/`. Every file there starts with `SYNTHETIC_`, CSVs carry a `synthetic_label` column and plots a red title: **synthetic smoke-test output, not a paper result**.

## Real runs (EC2)
```
bash scripts/run_all_markov.sh 6                 # RQ1-RQ5, resumable, logs in outputs/logs/
python scripts/export_for_paper.py --input outputs/rq1 outputs/rq2 outputs/rq2b outputs/rq3 outputs/rq4 outputs/rq5 --paper-dir <copy of the paper folder>
```
Or one RQ at a time: `make reproduce-rq3`. Staged form: `python scripts/run_experiment.py --config configs/rq1.yaml --stage prepare|run|evaluate`. Instance suggestions and estimated times: `docs/ec2_experiment_guide.md`. RQ1--RQ5, RQ2b, LQR2D, and RQ3-Ext finish in under 10 minutes on CPU. RQ6 runs Safety-Gymnasium PPO training, neural certificate calibration (`_ElementwiseBarrier` + `estimate_conditional_drifts`), and adversarial evaluation via `bash scripts/run_rq6_ec2.sh` (`ulimit -n 65536` required on Linux/MuJoCo EGL hosts; ~1.5 hours in parallel across 6 workers reusing PPO checkpoints on a 16-core/NVIDIA A10G host, or ~6--8 hours sequentially including PPO training).

## CLI
```
python -m stealth_emonitor.cli --help
stealth-emonitor check-certificates --config configs/default.yaml
stealth-emonitor budget --config configs/default.yaml --env nav2d
stealth-emonitor run --config configs/rq2.yaml [--stage prepare|run|evaluate] [--rq rq2] [--out outputs]
stealth-emonitor aggregate outputs/<run_id>
python scripts/make_plots.py --input outputs/<run_id> --output outputs/<run_id>/plots
stealth-emonitor export outputs/<run_id> --paper-dir <copy of paper>   # real_experiment runs only
```

## Layout
```
configs/      default.yaml (paper parameters), synthetic_demo.yaml, rq1-rq6.yaml, ablations/, sensitivity/, ec2/
src/stealth_emonitor/
  threat_model.py  simulation.py  cli.py
  envs/        grid navigation and LQR chains, Gymnasium attacker env, PRoTECT adapter (stub)
  methods/     certificates, stealth budget (Alg. 1), e-monitors (Alg. 2, LR-Mix, e-detectors)
  attacks/     h-transform, tilts, trigger, starvation, KL-budget wrapper
  baselines/   Direct, DAB, U-L/T-L, dummies, external stubs
  metrics/     VBA, pre-catch, false alarm, delay; seed statistics, bootstrap, Clopper-Pearson
  theory/      closed forms of Sec. 6 and numerical checks
  experiments/ run_rq1..rq6, ablation, sensitivity, aggregate, export, previews
  utils/       seeding, provenance (run records), io, logging, validation
scripts/      run_synthetic_demo.py run_experiment.py export_for_paper.py make_plots.py run_all_markov.sh
tests/        pytest suite (no network, no GPU)
docs/ audits/ outputs/
```

## Configuration
`configs/default.yaml` holds every design parameter of the draft with its location (benchmarks, horizons, tilts, starvation and trigger parameters, monitor settings, seeds, alpha levels). RQ configs inherit from it (`inherit:` key) and list their `stages`. `result_type` must be `synthetic_smoke_test` or `real_experiment`.

## Reproducibility
Fixed seeds give bit-identical outputs (tested). Every run writes `outputs/<run_id>/run_record.json` with code hash, resolved config, seeds, versions, hardware, times, solver settings and env steps. See `docs/reproducibility.md`.

## Tests
```
pytest -q        # about 15 s
ruff check .
mypy src
```

## Notes and scope
- **Exact chains (RQ1--RQ5, RQ2b, RQ3-Ext):** Verified numerically in floating point across finite chains (`Nav-2D`, `Nav-3D`, `LQR`, `Fine LQR`) with 3 fixed seeds (`1,000` trajectories/seed for RQ1--RQ4; `600`/seed for RQ5; `500` for RQ2b), plus 5-seed continuous `LQR2D`.
- **RQ6 (Safety-Gymnasium PPO):** Scaling diagnostic executed on `SafetyPointGoal1-v0` and `SafetyCarGoal1-v0` via `bash scripts/run_rq6_ec2.sh`.
- **Building and Tanks (PRoTECT):** External PRoTECT system definition files are not distributed; [protect_adapter.py](src/stealth_emonitor/envs/protect_adapter.py) provides the YAML/JSON adapter interface if external definitions are supplied.
