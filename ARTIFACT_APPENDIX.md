# Artifact Appendix

## A. Abstract
Python package `stealth_emonitor` with the simulators, certificates, attacks, e-monitors, baselines, theory checks and experiment pipeline of "Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers". RQ1-RQ5 run on a CPU in minutes to tens of minutes per RQ; every table and data figure is regenerated from result files.

## B. Description and checklist
- Algorithms: stealth budget map (Alg. 1), CC-Mix (Alg. 2), LR-Mix, fixed-lambda product, SR/CUSUM e-detectors.
- Programs: Python 3.11+, numpy, scipy, pandas, gymnasium, matplotlib, pytest.
- Data: none (benchmarks are generated); RQ6 needs Safety-Gymnasium.
- Hardware: any x86-64 or ARM CPU, 4 GB RAM; RQ6: one GPU.
- Output: CSV result files, LaTeX table rows, PGFPlots data, run records.
- Disk: < 200 MB with all outputs.
- Time: setup 5 min; tests and theory checks under a few minutes; RQ1-RQ5 see docs/ec2_experiment_guide.md.
- Badges sought: Available, Functional, Reproduced (RQ1-RQ5).
- Security, privacy and ethics: attack code runs only on local simulated chains; no network access.

## C. Access
Anonymous archive built with `make anonymous-archive` (excludes `_backup/`, `_paper_src/`, `outputs/`). Link: TODO (anonymous host).

## D. Installation
```
pip install -e .[dev]
make test        # unit, theory, CLI, reproducibility and no-fake-results tests
```

## E. Experiment workflow
Each RQ is one config; `make reproduce-rqN` writes `outputs/rqN/` with a run record; `make export` turns real runs into the paper's files.

## F. Claims and one command per claim
| Claim (paper) | Command | Evidence |
|---|---|---|
| C1 (Thm 6.2, Table 1, Fig. 4): the h-transform pays exactly log(1/h(x0)) and no attack is cheaper than the certificate's price | `make reproduce-rq1` | rq1_kl_vs_violation.csv: KL vs bound_V, bound_h |
| C2 (Thms 6.4, 6.8, Cor. 6.9, Table 2, Fig. 5a): pre-violation detection flips at eps/alpha; no monitor exceeds alpha/h0 under P^h | `make reproduce-rq2` | rq2_vba_vs_alpha.csv |
| C3 (Cor. 6.7, Fig. 5b): every violating path with QV <= Theta is caught | `make reproduce-rq2b` | rq2b_qv_vs_catch.csv |
| C4 (Prop. 6.11, Table 3): a monitor-aware attacker starves DAB; CC-Mix is not starved | `make reproduce-rq3` | rq3_adaptive.csv |
| C5 (Thm 6.10, Table 4): trigger detection and delay | `make reproduce-rq4` | rq4_trigger_delay.csv |
| C6 (Table 5): ablations | `make reproduce-rq5` | rq5_ablations.csv |
| C7 (all formal statements, small instances) | `make theory` | outputs/theory_checks/theory_checks.json |
| C8 (RQ6) | not reproducible yet | stubs; see TODO_IMPLEMENTATION.md |

## G. Evaluation
Compare regenerated CSVs with the paper's `code/results/` (docs/reproducibility.md). Security claims rest on proofs and on the theory checks, not on timing.

## H. Notes
The ACM CCS 2027 artifact call should be checked for the current badge definitions and required appendix fields (TODO_IMPLEMENTATION.md).
