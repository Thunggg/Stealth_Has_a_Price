# Phase 2 Execution Changelog (`PHASE2_EXECUTION_SPEC.md`)

## 1. Package & Repo Structure (P0-1)
- Restored canonical `src/stealth_emonitor/` package layout (`pip install -e ".[dev]"`).
- Removed duplicate/conflicting Prompt 1 files (`src/certs/`, `src/monitors/`, `src/eval/`, `src/envs/chain_grid.py`, `configs/issta_full_matrix.yaml`, `scripts/run_preflight_cpu.py`, and old `from src.*` test files).
- Kept `src/stealth_emonitor/envs/lqr2d.py` and migrated `PACCalibrator` to `src/stealth_emonitor/methods/pac_calibrator.py`.

## 2. Monitors, Latency & RQ1/RQ5 Fixes (P1-3, P1-5, P2-1, P2-3)
- `src/stealth_emonitor/methods/monitors.py` & `__init__.py`: Added `TemperedLRMix`, `tv_tempering_kappa`, `RatioPAC`, `RatioCUSUM`.
- `src/stealth_emonitor/metrics/latency.py` & `__init__.py`: Added `measure_monitor_latency` and `benchmark_monitors` (`p50_ms`, `p99_ms` for `B=1` and batch).
- `src/stealth_emonitor/experiments/run_rq5.py`:
  - `grid_size`: uses `c["H"]` for `h-transform` and `c["H_starve"]` for `starve-DAB`.
  - `model_error`: runs `TemperedLRMix` alongside `LRMix` and `CCMix`.
- `src/stealth_emonitor/experiments/export_paper_data.py`:
  - `tables_rq1`: formatted `log(1/V0)`, `log(1/h0)`, `KL` to `:.4f`.
  - `tables_rq5`: added `Tempered LR-Mix` column to `rq5_model_rows.tex`.
- `tests/test_tempered_t2.py`: Verified `TemperedLRMix` controls FA <= 0.05 under 20% feedback loss while preserving attack catch rate, plus `RatioPAC`/`RatioCUSUM` and latency benchmarking.

## 3. RQ6 Pipeline, Attacks, Baselines & EC2 Script (P2-2)
- `src/stealth_emonitor/baselines/behavior_guard.py` & `cusum_td.py`: Implemented real `BehaviorGuard` and `CUSUMTD` monitors with `.fit(...)` calibration.
- `src/stealth_emonitor/baselines/__init__.py` & `external_wrappers.py`: Exported `BehaviorGuard` and `CUSUMTD`; kept `S-L` (`SpatialSL`) in `EXTERNAL`.
- `src/stealth_emonitor/attacks/rl_attacks.py`: Implemented `pgd_obs_attack`, `trigger_action_attack`, `illusory_kl_attack`, `starvation_action_attack`.
- `src/stealth_emonitor/experiments/run_rq6.py`: Implemented stages 1–5 (`train_ppo`, `collect_rollouts`, `fit_certificate` with PyTorch MLP + `PACCalibrator`, `build_rq6_monitors`, `run_attacks_and_monitors`, `run`).
- `src/stealth_emonitor/experiments/export_paper_data.py`: Added `tables_rq6` (`rq6_rows.tex`) and `rq6_safety_gym.csv` to `RQ_FILES`.
- `configs/default.yaml` & `configs/rq6.yaml`: Tuned RQ6 parameters (`total_steps: 500000`, `n_envs: 8`, `train_episodes: 300`, `cal_episodes: 300`, `eval_episodes_per_seed: 200`).
- `scripts/run_rq6_ec2.sh`: Added resumable EC2 GPU runner script (`MUJOCO_GL=egl`, `OMP_NUM_THREADS=1`).
- `tests/test_rq6_components.py`: Added CPU mock-env tests covering all RQ6 components and `tables_rq6` export.

## 4. Paper LaTeX & BibTeX Fixes (P1-1..P1-7, P3-1)
- `paper/sections/theory.tex`: `"three assumptions"` -> `"two assumptions"`.
- `paper/sections/method.tex`: Added clarification on `j=0` (`lambda_0 = 1/kappa_-`) vs `j >= 1` after Eq. (3).
- `paper/sections/experiments.tex`: Updated RQ1 numbers to 4 decimals (`3.0846, 1.8197, 5.1882`), added Nav-2D `LR-Mix` explanation in RQ3, fixed `259` -> `258` in RQ4, added `Tempered LR-Mix` column in Table 5(c), updated §8.7 (RQ6) to reference `tables/rq6_rows.tex` without fabricating results.
- `paper/references_verified.bib`: Removed internal `note` from `kneissl2026anchor`.
- `paper/main.tex`: Updated CCS Concepts & keywords for ISSTA (Software Testing/Verification, Runtime Verification, CPS).
- `paper/sections/discussion.tex`: Added `TemperedLRMix` note and `\subsection{Threats to Validity}`.

## 5. Verification Outputs
- `python -m pip install -e ".[dev]" --no-build-isolation --no-deps`: Installed `stealth_emonitor-0.1.0` editable.
- `python -m pytest -v`: **74 passed in 17.20s**.
- `python -m stealth_emonitor theory-checks`: All **11/11** checks (`lemma_6_1` through `prop_6_11`) `"passed": true`.
- `python scripts/run_synthetic_demo.py --config configs/synthetic_demo.yaml`: Completed all RQ1–RQ5 smoke tests and wrote `outputs/synthetic_demo/SYNTHETIC_*`.
