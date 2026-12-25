# Idea fidelity report (topic R11)

Source checked: `R11_Stealth_Has_a_Price_plan.pdf` (3 pages, read in full on 2026-11-27) against Section 2 of `PROMPT_R11_Stealth_Has_a_Price.md`.

## LOCKED PAPER SPECIFICATION

| Field | Locked value | Matches idea PDF |
| --- | --- | --- |
| Topic ID | R11 (idea 5.1 in the report) | yes |
| Title | Stealth Has a Price: Certificate-Calibrated e-Monitors against Adaptive Attackers | yes |
| Venue | ACM CCS 2027, 12-page body | yes (PDF lists CCS as the target, with L4DC/CDC/NeurIPS/SaTML as alternatives) |
| Problem | Certificate V >= 0, V >= 1 on U, E[V(x_{t+1})|F_t] <= V(x_t), so P(hit U) <= V(x_0) <= eps. Attacker changes closed-loop law P -> Q and may know the monitor. | yes |
| Gap | Giacobbe et al. (arXiv:2610.19701) and Cao et al. (arXiv:2610.27726) monitor the same hypothesis against random mismatch, with no "hit before alarm" bound; Cao et al. note trajectories can approach the unsafe region without triggering the monitor. | yes; verified in Cao et al. Remark 5 (p. 7) |
| Method (order fixed) | (1) certificate as stealth budget map: minimal KL cost of forcing a violation from each state, attained by Doob h-transform; (2) monitor with mixture and product e-processes calibrated by the certificate; (3) evaluate against adaptive attackers who know the monitor. | yes |
| T1 | KL(Q||P) >= kl(Q(A)||V(x_0)) for Q(A) > V(x_0); sure violation costs >= log(1/V(x_0)) nats, attained by h-transform. | yes |
| T2 | Mixture LR monitor over K attacks: Q_k(violation before alarm) <= K eps/alpha. | yes |
| T3 | Product e-process (1+lambda D_s), |lambda D_s| <= 1/2: log E_t >= lambda (V_t - V_0) - lambda^2 QV_t; pathwise tripwire unless QV exceeds explicit threshold. | yes |
| T4 | No level-alpha monitor catches an h-transform attack before violation with probability above a function of eps/alpha. | yes |
| T5 | Detection delay after a backdoor trigger via CUSUM / Shiryaev-Roberts e-detectors. | yes |
| Empirical hypothesis | Adaptive betting (DAB) may suffer "bet starvation"; fixed lambda-grid mixture fixes it at a log(grid size) loss. | yes |
| Experiment family | Benchmarks of the two October 2026 papers (tanks/building, LQR, 2-D/3-D navigation) with exact h-transform attacks on a grid; Safety-Gymnasium-style PPO with statistical certificates; PGD, trigger, illusory, bet-starvation attacks; baselines: the two monitors, BehaviorGuard, CUSUM on TD error. | yes |
| Risks | T2 needs a nominal likelihood (model error); competing groups; high-dimensional certificates are PAC, weakening T3. | yes |

## Differences between the PDF and Section 2

None in substance. Items worth recording:

1. The PDF states "all theorems are conjectures to be proved". The manuscript therefore labels each result by its actual proof status (see `math_audit.md`).
2. T4 is stated in the PDF only as "a function of eps/alpha". The manuscript makes it precise as Q_h(alarm before violation) <= alpha / P_{x0}(hit U), which equals alpha/V(x_0) for a tight certificate and is at least alpha/eps otherwise. This sharpens wording; it does not change the theorem direction.
3. The PDF says the h-transform "attains" the bound of T1. This is exact only when V(x_0) equals the true hitting probability (a tight certificate). For a conservative certificate the h-transform cost log(1/P(hit)) is at least log(1/V(x_0)). The manuscript states this condition explicitly.
4. BehaviorGuard is named as a baseline in the PDF. No verified primary source was found during citation verification (see `references_rejected.md`). It stays in the experiment plan as a TODO baseline with `[Citation needed]`.
5. ANCHOR, TMT, VETO, PAC-C, What Zero Detections Certify are named only by short name and OpenReview id. Their full titles are taken from `index.csv`/OpenReview where available; otherwise they are listed in `citation_todo.md`.

## Text in PDFs that reads like instructions

None found in the idea PDF, the reading guide or the reference PDFs.
