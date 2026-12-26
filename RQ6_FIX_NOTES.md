# RQ6 Diagnostic & Fix Notes

## 1. Root Cause of Negative `median_delay`
- **Previous bug** (`src/stealth_emonitor/experiments/run_rq6.py`):
  `caught_delays = al[viol_flags & alarmed] - tau_arr[viol_flags & alarmed]`.
  Because the episode loop breaks immediately at the first `cost > 0` step (`tau_arr`), any pre-violation alarm satisfies `al <= tau_arr`, so `al - tau_arr` was always `<= 0` (reporting negative lead time as `median_delay`, down to `-134.6`).
- **Fix**:
  - For `trigger` attacks (starting at `nu`), delay is computed strictly over post-trigger detections `alarmed & (al >= nu)` (and `<= tau_arr` on violating episodes) as `al[post] - nu` (`>= 0`).
  - For non-trigger attacks (`nominal`, `pgd`, `illusory`, `starve`), delay is computed from episode start `t = 0` (`al[alarmed]`, `>= 0`), or `NaN` when no alarms fire.
  - Added an explicit `ValueError` guard in `export_paper_data.py::tables_rq6` if any `median_delay < 0`, and kept both `p50_latency_ms` and `p99_latency_ms` in `rq6_rows.tex`.

## 2. Root Cause of High `eta_pac` (0.28–0.41) & `CC-Mix-8` 73% False Alarms
- **Previous bug** (`fit_certificate` in `run_rq6.py`):
  1. `fit_certificate()` trained an unnormalized MLP on raw Safety-Gymnasium observations with only **20 full-batch Adam steps** (`epochs=20, lr=1e-3`), leaving `V_phi` underfit with large step-to-step defects (`eta_pac` = `0.277–0.409`).
  2. With `eta_pac ≈ 0.32`, `Ratio-PAC` (`V_n / (V_p + eta_pac)`) and `Ratio-CUSUM` had step ratios `< 1`, yielding `0.0%` catch.
  3. `kappa_minus_p99` used the `0.99` quantile of `-diffs` on calibration rollouts; on 500-step evaluation rollouts, tail decreases below `-kappa_minus_p99` triggered `CC-Mix` line-2 (`d < -km - 1e-12`, `stat = +inf`) on ~73% of nominal episodes.
  4. Note on `cp_ucb ≈ 0.85`: unconstrained PPO agents in `SafetyPointGoal1-v0` / `SafetyCarGoal1-v0` incur `cost > 0` in ~77–85% of episodes, which `cp_ucb` accurately reflects.
- **Fix**:
  - Standardized observations (`obs_mean`, `obs_std`) inside `fit_certificate()` (propagated to `cert_fn` and `grad_fn`).
  - Switched to mini-batch Adam (`epochs=60`, `batch_size=2048`, `lr=3e-3`, `weight_decay=1e-4`) with stronger drift weight (`10.0 * loss_drift`) and `cal_episodes=400` in `configs/default.yaml`.
  - Set `kappa_minus_p99 = max(1e-3, max(-diffs_all) * 1.05)` and added logging for `mean_V0`, `min_V_unsafe`, `p50/p95/p99_defect`, `eta_pac`, `cp_ucb`, and `ccmix_line2_frac`.

## 3. Local Verification
- `python -m pytest -v tests/test_rq6_components.py tests/test_no_fake_results.py`: **5 passed** (`1.39s`), including non-negative `median_delay` check and `ValueError` audit test in `tables_rq6`.
- Note: `outputs/rq6/rq6_safety_gym.csv` and `paper/tables/rq6_rows.tex` still hold the previous EC2 run until RQ6 is re-run on EC2 GPU with the updated `fit_certificate()`.
