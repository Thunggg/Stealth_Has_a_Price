# Plan versus draft differences

Plan: `R11_Stealth_Has_a_Price_plan.pdf` (read through `paper/audit/idea_fidelity_report.md` and the draft). The code follows the draft.

## Theory targets
| Plan target | Draft result | Location | Change | Consequence for code |
|---|---|---|---|---|
| T1: KL >= kl(Q(A) \|\| V(x0)); sure violation >= log(1/V(x0)), attained by h-transform | Thm 6.2 + Lemma 6.1 | Sec. 6 | sharpened: kl(q\|\|h0) >= kl(q\|\|eps); attained only for tight V (V(x0) = h(x0)) | `t1_lower_bound` takes either h0 or eps; check uses both |
| (none) | Lemma 6.3 drift budget | Sec. 6 | added | exact check `check_lemma63` |
| T2: Q_k(VBA) <= K eps/alpha | Thm 6.4 | Sec. 6 | weakened: silent violations <= K h0/alpha; VBA <= rho_k K eps/alpha with one-step ratio rho_k (plan claim false in general at the last step) | `t2_silent_bound`, `t2_vba_bound(rho_k)`; MC check of the silent bound |
| (none) | Prop. 6.5 Direct = LR test vs P^h | Sec. 6 | added | `check_prop65` |
| T3: log E_t >= lambda dV - lambda^2 QV, \|lambda D\| <= 1/2 | Thm 6.6 (a),(b),(c) + Cor. 6.7 | Sec. 6 | extended with relative bets (b) and mixture loss log\|G\| (c) | `check_t3_pathwise`, `check_cor67` |
| T4: no level-alpha monitor catches h-transform with prob above f(eps/alpha) | Thm 6.8: P^h(T < inf) <= alpha/h0 | Sec. 6 | made precise | `check_t4` |
| (none) | Cor. 6.9 eps/alpha dichotomy | Sec. 6 | added | `dichotomy_regime`; RQ2 |
| T5: delay via CUSUM/SR e-detectors | Thm 6.10 (a)-(c) | Sec. 6 | added horizon calibration (a) | `EDetector(n_cal)`, `check_t5a` |
| hypothesis: bet starvation | Prop. 6.11 (deterministic) | Sec. 6 | promoted to a proposition | `check_prop611` |

11 draft results (2 lemmas, 5 theorems, 2 propositions, 2 corollaries) cover the 5 plan targets; none was dropped.

## Experiments and baselines
| Plan | Draft | Location | Consequence | Question for authors |
|---|---|---|---|---|
| Tanks / Building benchmarks | listed as planned (Table 6), not run | App. B | `envs/protect_adapter.py` stub, `not_implemented_requires_manual_data` | none |
| Safety-Gymnasium PPO with statistical certificates; PGD, trigger, illusory, starvation | RQ6 planned, not run; text says protocol "implemented" | Sec. 7.7 | `run_rq6.py`: PPO training written, certificate and attack stages stubs | The scaffold certify/attack stages raise NotImplementedError; reword "implemented the protocol"? |
| Baselines: the two monitors | Direct, DAB, U-L, T-L | Sec. 7.1 | implemented | none |
| Giacobbe S-L spatial variant and expert mixtures | not used, listed in draft TODO | audit/TODO | `SpatialSL` stub; mixtures `intentionally_out_of_scope` | include S-L before submission? |
| BehaviorGuard, CUSUM on TD error | RQ6 only | Sec. 7.7 | adapter stubs | none |
| (none) | SR/CUSUM e-detectors in RQ4 | Sec. 7.5 | implemented | none |
| (none) | RQ5 ablations (grid size, DAB gamma, model error) | Sec. 7.6 | implemented | none |
| seeds (not stated) | 3 seeds x 1000 trajectories | Sec. 7.1 | default 3 seeds, kept to match the draft; the code prompt suggests >= 5 when unstated | raise to 5 for the camera-ready? |
| Nav-3D in all RQs | Nav-3D only in RQ1-RQ2 | draft TODO | configs follow the draft; add Nav-3D cases in rq3/rq4 configs if wanted | none |
