# EC2 experiment guide

RQ1-RQ5 are CPU-only, single-threaded per stage, and need no data. RQ6 needs a GPU and manual provisioning.

Run-time figures below are **estimates** from the number of simulated steps (B x horizon x cases), not measurements. Record the real times from `run_record.json` (start_time, end_time).

| Config | Cores | Memory | Estimated time (1 vCPU) | Suggested instance | Command | Outputs |
|---|---|---|---|---|---|---|
| configs/rq1.yaml | 1 | < 2 GB | minutes (exact solves) | any; c7i.large | `make reproduce-rq1` | outputs/rq1/rq1_kl_vs_violation.csv, rq1_bound_curves.csv, rq1_budget_map_nav2d.csv |
| configs/rq2.yaml | 1 | < 4 GB | tens of minutes | c7i.xlarge | `make reproduce-rq2` | outputs/rq2/rq2_vba_vs_alpha.csv |
| configs/rq2b.yaml | 1 | < 2 GB | minutes | c7i.large | `make reproduce-rq2b` | outputs/rq2b/rq2b_qv_vs_catch.csv |
| configs/rq3.yaml | 1 | < 4 GB | tens of minutes | c7i.xlarge | `make reproduce-rq3` | outputs/rq3/rq3_adaptive.csv |
| configs/rq4.yaml | 1 | < 2 GB | minutes | c7i.large | `make reproduce-rq4` | outputs/rq4/rq4_trigger_delay.csv |
| configs/rq5.yaml | 1 | < 2 GB | tens of minutes | c7i.xlarge | `make reproduce-rq5` | outputs/rq5/rq5_ablations.csv |
| configs/ablations/*.yaml | 1 each | < 2 GB | part of RQ5 | c7i.large | `python -m stealth_emonitor run --config configs/ablations/grid_size.yaml` | rq5_ablations.csv (one part) |
| configs/sensitivity/*.yaml | 1 per value | < 4 GB | RQ3 time x number of values | c7i.xlarge | `python -c "from stealth_emonitor.experiments.run_sensitivity import main; from stealth_emonitor.utils.io import load_config; main(load_config('configs/sensitivity/starve_push_lqr.yaml'), 'outputs')"` | one run dir per value |
| configs/rq6.yaml | 8 + 1 GPU | 32 GB GPU | draft estimate about 40 GPU hours (unverified) | g5.2xlarge or larger | stages 2-5 must be implemented first | none yet |

The whole RQ1-RQ5 campaign in parallel: `bash scripts/run_all_ec2.sh 6` on a 8-vCPU compute-optimised instance (suggestion: c7i.2xlarge). The script skips completed stages (resumable), writes `outputs/logs/<stage>.log`, and runs the evaluate stage (seed aggregation and previews) at the end.

## Steps
1. Launch an Ubuntu instance with Python 3.11+; `git clone` or unzip the anonymous archive.
2. `python -m venv .venv && . .venv/bin/activate && pip install -e .[dev]`
3. `make test && make theory` (a few minutes at most)
4. `bash scripts/run_all_ec2.sh 6`
5. Copy the paper folder, then `python scripts/export_for_paper.py --input outputs/rq1 outputs/rq2 outputs/rq2b outputs/rq3 outputs/rq4 outputs/rq5 --paper-dir <paper copy>`; rebuild the PDF.
6. Compare with the draft (docs/reproducibility.md).

## RQ6 (after implementing stages 2-5)
`pip install -r requirements-gpu.txt` on a GPU instance, set `rq6.ppo.*`, then `make reproduce-rq6`.
