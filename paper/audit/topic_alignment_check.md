# Topic alignment check (idea PDF vs final manuscript)

| Item | Idea PDF | Manuscript | Match |
| --- | --- | --- | --- |
| Title | Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers | identical | yes |
| Keywords | certificates, e-processes, stealthy attacks, h-transform | runtime monitoring; supermartingale certificate; e-process; stealthy attack; Doob h-transform; RL security | yes |
| Problem / gap | certificate monitors vs random mismatch, no hit-before-alarm bound; Cao Remark 5 | Intro para 1-2, Sec. 4 end | yes |
| Method step 1 | stealth budget map, min KL via h-transform | Sec. 5.1, Alg. 1 | yes |
| Method step 2 | mixture and product e-processes calibrated by certificate | Sec. 5.2 (CC-Mix, LR-Mix, e-detectors), Alg. 2 | yes |
| Method step 3 | adaptive attackers who know the monitor | Sec. 5.3, RQ3 | yes |
| T1 | KL >= kl(Q(A)||V0); log(1/V0); h-transform | Thm 6.2 (+ exactness condition) | yes |
| T2 | mixture LR, K eps/alpha | Thm 6.4 (silent violations; VBA with rho_k) | yes, sharpened |
| T3 | product e-process, log E >= lambda dV - lambda^2 QV, tripwire | Thm 6.6, Cor 6.7 | yes |
| T4 | no level-alpha monitor beats a function of eps/alpha | Thm 6.8 (alpha/h0), Cor 6.9 | yes |
| T5 | delay via CUSUM/SR e-detectors | Thm 6.10 | yes |
| Empirical hypothesis | DAB bet starvation; fixed grid fixes at log(grid) loss | Prop 6.11, RQ3, RQ5 (confirmed on Nav-2D; on smooth LQR all model-free monitors lose to a QV-hiding attacker) | yes |
| Experiments | tanks/building, LQR, 2-D/3-D navigation, exact h-transform on grid; Safety-Gym PPO; PGD/trigger/illusory/starvation; baselines two monitors, BehaviorGuard, CUSUM-TD | LQR, Nav-2D, Nav-3D exact (run); Building/Tanks and Safety-Gym protocol only (Table 6, RQ6) | partial: Building/Tanks/SG not run (TODO) |
| Ablations, adaptive attacker | required | RQ3, RQ5 | yes |
| Figures | overview two-panel, pipeline, threat model, theory deps, setup, result plots | all present | yes |
| Related work centred on gap | yes | Sec. 9 | yes |
| Forbidden drifts | no merger with R04; no new domain | none found | yes |
