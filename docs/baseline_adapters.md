# Baselines and adapters

| Baseline | Source | File | Kind |
|---|---|---|---|
| Direct, M_t = V(x_t)/V(x_0) | Cao et al. 2026 | `baselines/direct.py` | implemented |
| DAB, adaptive betting (their Eq. 4), gamma = 0.92, U = 100 | Cao et al. 2026 | `baselines/dab.py` | implemented |
| U-L / T-L log-return betting (their Eq. 5), window 100, scale 50, lambda_max 0.75, 31 grid points | Giacobbe et al. 2026 | `baselines/giacobbe_window.py` | implemented (single account, as in the draft) |
| SR / CUSUM e-detectors | Shin et al. 2024 | `methods/monitors.py::EDetector` | implemented |
| S-L spatial variant | Giacobbe et al. 2026 | `baselines/external_wrappers.py::SpatialSL` | adapter stub |
| BehaviorGuard | Yu et al. 2026 | `baselines/external_wrappers.py::BehaviorGuard` | adapter stub |
| CUSUM on TD error | RQ6 plan | `baselines/external_wrappers.py::CUSUMTD` | adapter stub |
| NeverAlarm, RandomAlarm | none | `baselines/dummy.py` | test dummies only, never reported |

## Interface
Every monitor implements `reset(B, V0)` and `update(Vp, Vn, active, info)` and exposes `stat` (log evidence, shape (B,)). Monitors whose stake an attacker can read implement `stake_positive()`. LR-Mix receives `info = (state_idx, move_idx)`.

## Expected inputs and outputs of the stubs
- BehaviorGuard: input, per-step observation-action pairs of the deployed PPO policy; output, an alarm time. Needs the released detector.
- CUSUM-TD: input, TD errors delta_t = r_t + gamma V_phi(s_{t+1}) - V_phi(s_t) from a value net fitted on clean rollouts; output, CUSUM alarm time at a threshold calibrated on held-out clean runs.
- S-L: input, increments plus a region index per step; output, log-wealth summed over regions.
Each stub raises `ExternalBaselineUnavailable` naming the missing dependency.
