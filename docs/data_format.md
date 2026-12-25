# Data formats

## No external data for RQ1-RQ5
All benchmarks are built from the parameters in `configs/default.yaml` (draft App. B). Nothing is downloaded.

## Chain format (`envs/chains.py::Chain`)
`nxt: int[n, M]` successor indices; `prob: float[n, M]` row-stochastic; `unsafe, done: bool[n]`; `x0: int`; optional `coords`.

## PRoTECT systems (Building, Tanks), not provided
`load_protect_system(kind, path)` expects, under `data.root/<kind>/`:
- `system.json`: state bounds, grid resolution per dimension, time step, drift coefficients, noise covariance, unsafe set as boxes, initial state;
- `barrier.json`: SOS barrier polynomial (monomial exponents and coefficients) and its claimed bound eps.
The adapter will grid the system into a `Chain`, check the barrier with `check_supermartingale`, and report any violation. TODO: needs the exact PRoTECT export format.

## Output schemas (identical to the draft's `code/results/`)
| File | Columns |
|---|---|
| rq1_kl_vs_violation.csv | env, cert, attack, param, QA, KL, V0, h0, bound_V, bound_h |
| rq1_bound_curves.csv | env, cert, QA, bound |
| rq1_budget_map_nav2d.csv | cert, x, y, budget, unsafe |
| rq2_vba_vs_alpha.csv | monitor, alpha, alarm_rate, viol_rate, pre_catch_given_viol, vba, env, cert, attack, seed, h0, V0, kappa_minus, kl_mean |
| rq2b_qv_vs_catch.csv | attack, qv, caught, kl, theta, kappa_minus, c, eps, lam |
| rq3_adaptive.csv | monitor, alpha, alarm_rate, viol_rate, pre_catch_given_viol, vba, env, cert, attack, seed, kl_mean |
| rq4_trigger_delay.csv | env, cert, theta, seed, monitor, false_alarm_pre, det_rate, delay_mean, delay_median, vba, viol_rate, kappa_minus, drift_median |
| rq5_ablations.csv | ablation, value, attack, seed, pre_catch, viol, env, vba, monitor, false_alarm (by ablation) |
Derived: `plot_rq2_<env>-<cert>_<monitor>.csv` (label, monitor, alpha, eps_alpha, pre, pre_sd, h0, t4), `rq1_bound_<env>_<cert>.csv`, `rq1_pts_<env>_<cert>_{tilt,htr}.csv`, `rq1_map_h.csv`, `rq2b_{caught,missed,theta}.csv`, `plot_rq5_grid.csv`, and `tables/{rq1,main_results,rq3,rq4,rq5_grid,rq5_gamma,rq5_model}_rows.tex`.

## Run record (`outputs/<run_id>/run_record.json`)
run_id, result_type (`synthetic_smoke_test` or `real_experiment`), code_version (git commit or sha256 of the source), config (resolved, incl. threat model and completed stages), seeds, package_versions, hardware, start_time, end_time, solver settings, env_steps, outputs.

## RQ6 (manual)
Safety-Gymnasium environments `SafetyPointGoal1-v0`, `SafetyCarGoal1-v0`; PPO checkpoints are written by `run_rq6.train_ppo`. Backdoored and clean policies must be stored in separate files with sha256 hashes in the run record.
