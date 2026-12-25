# Paper implementation spec

Source: `paper/main.pdf` and its LaTeX (`sections/`, `appendix/`, `figures/pgfplots_results.tex`), scaffold `paper/code/`.

## Title and problem
**Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers** (ACM CCS 2027 target).

A supermartingale certificate V bounds the probability eps = V(x0) that a controlled Markov chain hits an unsafe set U. Runtime e-process monitors (Cao et al. 2026; Giacobbe et al. 2026) test the certificate with anytime-valid false-alarm control but assume deviations are random. The paper asks what an adaptive, monitor-aware attacker who changes the closed-loop kernel P to Q pays, in path KL, to cause a violation before an alarm, and which monitors force it to pay.

## Methods
| Name | Draft location | Code |
|---|---|---|
| Stealth budget map and cheapest attack | Alg. 1, Sec. 5.1, Eq. 1 | `methods/stealth_budget.py`, `attacks/kernels.py::h_transform` |
| CC-Mix (model-free mixture e-monitor) | Alg. 2, Eqs. 2-3 | `methods/monitors.py::CCMix` |
| Fixed-lambda product | Sec. 5.2, Thm 6.6(a), RQ2b | `methods/monitors.py::FixedLambda` |
| LR-Mix (model-based) | Sec. 5.2, Thm 6.4 | `methods/monitors.py::LRMix` |
| SR / CUSUM e-detectors with horizon calibration | Sec. 5.2, Thm 6.10 | `methods/monitors.py::EDetector` |

## Equations implemented
- Eq. 1 h-transform P^h(x,y) = P(x,y)h(y)/h(x).
- Eq. 2 absolute bets lambda_j = kappa_-^{-1} 2^{-j}, j = 0..4; Eq. 3 relative bets rho/V(x_{s-1}), rho in {1, 1/2, 1/4}.
- Product e-process prod(1 + lambda_s D_s), D_s = V(x_s) - V(x_{s-1}); threshold log(1/alpha).
- Binary KL kl(q||p); T1 bound; Theta_j of Cor. 6.7; alpha/h0 of Thm 6.8; delay bound of Thm 6.10; starvation sums of Prop. 6.11 (`theory/bounds.py`).
- Tilt Q_theta(x,.) proportional to P(x,.) exp(theta (V(y) - V(x))).
- DAB stake lambda_t = min(max(S_t/(Q_t+eps), 0), U, 1/V(x_t)) with S, Q discounted by gamma (Cao et al. Eq. 4).
- U-L / T-L log-return stake maximisation over a 31-point grid on [0, 0.75] (Giacobbe et al. Eq. 5, single account).

## Spaces and processes
- Finite absorbing Markov chains: state index, successor table `nxt[x, m]`, probabilities `prob[x, m]`, flags `unsafe`, `done`.
- Nav-2D: 31x31 grid, goal-directed probability 0.8, lava [20,29]x[2,9], start (0,0), goal (30,30).
- Nav-3D: 15^3 grid, lava [9,13]x[1,4]x[0,14].
- LQR: 1-D closed loop dx = (a - k)x dt + sigma dW on [-4,4], 1201 cells, dt = 1e-3, Gaussian increments truncated at 4 sigma sqrt(dt) with exact-mean weights, unsafe |x| >= 3, mission end rate 0.5. Fine-step: dt = 2.5e-4, 2401 cells.
- Certificates: V = h (tight), dilated V_delta (Nav), cosh barrier (LQR).
- Gymnasium env for an RL attacker: `envs/gym_env.py::AttackerChainEnv` (action = kernel index; obs = state and V).

## Threat model (Sec. 3, Fig. 2)
Attacker controls the closed-loop law (actuation, observation, trigger channels), is adaptive, reads the monitor state, knows V and P, keeps Q << P locally, cannot spoof the monitor's sensing or change V. Cost: path KL in nats. Success: violation not pre-empted (tau < infinity and T >= tau). Encoded in `threat_model.py` and `configs/default.yaml::threat_model`.

## Metrics
Violation rate, pre-violation catch | violation, VBA, silent violation rate, false-alarm rate under P, alarm before trigger, detection after trigger, median delay, QV at sigma_c, path KL. Seed mean and std (3 seeds), bootstrap CI, Clopper-Pearson.

## Baselines
Direct and DAB (Cao et al. 2026), U-L and T-L (Giacobbe et al. 2026), SR and CUSUM e-detectors (Shin et al. 2024). RQ6 only: BehaviorGuard, CUSUM on TD error (adapter stubs).

## Protocol per RQ
| RQ | Claim | Cases | Config |
|---|---|---|---|
| RQ1 | T1 exact | Nav-2D, Nav-3D, LQR; all certificates; tilts and h-transform; exact solves | `configs/rq1.yaml` |
| RQ2 | T2-T4, eps/alpha dichotomy | (Nav-2D,h), (Nav-3D,h), (LQR,h), (LQR,cosh); nominal, h-transform, 2 tilts; 3 seeds x 1000; alpha in 7 levels | `configs/rq2.yaml` |
| RQ2b | Cor. 6.7 | fine LQR, cosh, fixed lambda = 1/(2 kappa_-); h-transform + tilts 10/20/40; 500 paths | `configs/rq2b.yaml` |
| RQ3 | Prop. 6.11 | (Nav-2D,h), (LQR,cosh); static push, starve-DAB, starve-U-L | `configs/rq3.yaml` |
| RQ4 | T5 | (LQR,cosh) nu=300, theta 10/40; (Nav-2D,h) nu=20, theta 4/16 | `configs/rq4.yaml` |
| RQ5 | ablations | grid size, DAB gamma, nominal-model error | `configs/rq5.yaml`, `configs/ablations/` |
| RQ6 | learned policies | Safety-Gymnasium PPO + PAC certificates; not run in the draft | `configs/rq6.yaml` |

## Assumptions
A1 certificate valid for P; A2 decreases bounded by kappa_-; countable state space; local absolute continuity of Q.

## Limitations stated in the draft
Cor. 6.7 is vacuous unless kappa_- < (c - eps)/(2 log(|G|/alpha)); LR-Mix needs a correct nominal; starvation result deterministic only; 3 seeds; RQ6 and PRoTECT benchmarks not run.

## Conceptual only
Figures 1, 2, 3, 6, 7 (TikZ). Remark 6.12 (PAC) is a sketch.

## Needs external data or software
Safety-Gymnasium, Stable-Baselines3, torch, GPU (RQ6); PRoTECT system files (Building, Tanks); BehaviorGuard code.

## Placeholders in the draft
Table 6 (4 planned rows), RQ6 answer.
