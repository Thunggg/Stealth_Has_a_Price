# Math-to-code audit

Started from `paper/audit/math_audit.md` and `theorem_dependency_graph.md`; every row below was rechecked against the LaTeX and then tested. Theory-check results: `stealth-emonitor theory-checks` writes `outputs/theory_checks/theory_checks.json`. All 11 checks pass locally (pytest `tests/test_theory_checks.py`).

| Paper object | Implementation | Discretisation / numerics | Edge cases | Consistent? | Test |
|---|---|---|---|---|---|
| Def. 4.1 certificate | `check_supermartingale`: max over non-absorbing x of (PV)(x) - V(x); inf if V < 0 or V < 1 on U | float, tolerance 1e-9 in `build`; exact Fraction version for small chains | absorbing states excluded; done states may have V = 0 | yes | `test_processes.py` |
| Lemma 6.1 h <= V | `hitting_probability` sparse solve; compare with every V | spsolve, residual checked in test | h = 1 on U, 0 on done | yes | `check_lemma61` |
| Eq. 1 h-transform | `h_transform`; rows with h(x) = 0 left nominal | division guarded | transition to done gets probability 0 | yes | `test_attacks.py` |
| Thm 6.2 T1 | `path_kl` value iteration (tol 1e-12), `violation_probability` linear solve, `t1_lower_bound` | path KL truncated when the increment < 1e-12 | KL = inf if Q not << P | yes; KL(P^h) = log(1/h0) within 1e-6 on a 226-state grid | `check_t1` |
| Lemma 6.3 | `expected_positive_drift` and `violation_by_n`, exact backward induction | finite horizons n = 20, 80 | none | yes | `check_lemma63` |
| Thm 6.4 T2 | `LRMix`; MC false alarm and silent violations, Clopper-Pearson 99% lower bound compared with alpha and K h0/alpha | B = 2000 | H = 200-300 truncation can only lower alarm counts | yes | `check_t2a`, `check_t2b` |
| Prop. 6.5 | Direct vs single-kernel LR-Mix on identical paths | identical alarm times; log statistics equal to float precision | none | yes | `check_prop65` |
| Thm 6.6 T3 (a) | `FixedLambda`, lambda capped at 1/(2 kappa_-) | random increments in [-kappa_-, kappa_-] | log(1+u) >= u - u^2 needs u >= -1/2 | yes; slack >= -1e-9 | `check_t3_pathwise` |
| Thm 6.6 (b) | relative bets rho/V | slack >= -1e-9 (float rounding) | V near 0 guarded at 1e-12 | yes | same |
| Thm 6.6 (c) | `CCMix` log-mean-exp of components | component lambda_0 = 1/kappa_- lies outside the (a) range | see note 1 | yes | same |
| Alg. 2 line 2 | decrease below -kappa_- sets stat = +inf | tolerance 1e-12 | never triggered under P by construction | yes | `test_methods.py` |
| Cor. 6.7 | `tripwire_theta`; fine LQR, fixed lambda | dt = 2.5e-4, 2401 cells; Theta = 0.050 | vacuous when Theta <= 0 (coarse LQR: Theta < 0) | yes; check passes (counts in theory_checks.json; small instance, not the paper's RQ2b run) | `check_cor67` |
| Thm 6.8 T4 | MC alarm rate under P^h at alpha = h0/4 vs alpha/h0 | B = 3000 | none | yes | `check_t4` |
| Cor. 6.9 | `dichotomy_regime(eps, alpha)` | closed form | regime eps/kappa_U < alpha < eps unresolved (stated in draft) | yes | `test_theory_checks.py` |
| Thm 6.10 T5 (a) | `EDetector(n_cal)`, alarm at mean R >= n/alpha; CUSUM never alarms before SR | B = 1000, n = 300 | none | yes | `check_t5a` |
| Thm 6.10 (b),(c) | `t5_delay_bound`, `t5_violation_before_alarm` closed forms | none | needs mu <= kappa | closed form only; empirical delay is RQ4 | `test_theory_checks.py` |
| Prop. 6.11 | `starvation_sequence`, `dab_discounted_sums`, DAB on the sequence | exact | gamma in (0,1); gamma = 1 not starved (RQ5) | yes: S_{2i-1} = -gamma^{2i-1} a, zero stake on all pushes, log-wealth 0 | `check_prop611` |
| LQR chain | exact-mean Gaussian weights, truncation 4 sigma sqrt(dt) | dt = 1e-3 (paper), 1e-2 (smoke tests) | see note 2 | yes | `test_processes.py` |

## Notes
1. **CC-Mix grid vs Thm 6.6(a).** Eq. 2 starts at lambda_0 = 1/kappa_-, while the pathwise bound (a) is stated for lambda <= 1/(2 kappa_-). The lambda_0 component is still a valid e-process (1 + lambda D >= 0 under A2), so false-alarm control holds; the mixture bound (c) applies with the best component chosen among the admissible ones. Not an inconsistency, but the text could say that lambda_0 only adds power. The code checks (c) with admissible components only.
2. **Discretisation of the LQR.** The draft's continuous SDE is replaced by a chain; all theorems are stated for the chain, so no discretisation error enters the theory checks. The fine-step LQR (dt = 2.5e-4) is needed only to make Cor. 6.7 non-vacuous. Refinement dt = 1e-3 -> 2.5e-4 changes h(x0) from 0.00558 to 0.00578 (computed by `stealth-emonitor check-certificates`); quantities reported per benchmark use the stated dt.
3. **Draft text vs scaffold on RQ6** (`paper_inconsistency_detected`): Sec. 7.7 says the protocol is implemented; the scaffold's certify and attack stages are stubs.
4. **Float certificate check.** Def. 4.1 is checked in floating point (tolerance 1e-9) for the paper-size chains; the sound exact check (`check_supermartingale_exact`) is practical only for small rational chains. TODO: interval-arithmetic check for the paper-size chains.
