# Reviewer-style self-audit (as a critical ACM CCS 2027 reviewer)

**Locked topic.** R11, Stealth Has a Price. The manuscript matches the idea PDF (topic_alignment_check.md); experiments are partial (Building/Tanks and Safety-Gymnasium not run).

**Contributions.** (1) KL price of a violation set by the certificate, h-transform as cheapest attack, impossibility alpha/h0. (2) Violation-before-alarm guarantees: LR-Mix (silent violations), Direct = LR vs h-transform, pathwise tripwire for CC-Mix, delay bound. (3) Adaptive-attacker evaluation with exact grids.

**Novelty evidence.** novelty_check.md: no paper links certificates, h-transform and pre-violation monitoring; Singh (2610.18948) is the closest adversarial-monitoring work and is contrasted. Caveat: OpenReview could not be read; five ICLR 2027 submissions named in the plan were not checked.

**Likely objections and weakest points.**
1. *Theory is simple.* T1 and T4 are short consequences of the KL chain rule and conditioning. Response: the contribution is the framing (certificate = price; h-transform = cheapest attack) and its operational consequence (eps/alpha dichotomy), confirmed exactly. Risk: a theory reviewer may still call it incremental.
2. *Small benchmarks.* All runs are low-dimensional chains; no learned policies were run (RQ6 empty). This is the biggest weakness for CCS. Must run at least one Safety-Gymnasium agent before submission.
3. *CC-Mix is never best on static attacks* (Table 2); its benefit shows only against starvation on Nav-2D, and it loses to a QV-hiding attacker on smooth LQR. Reviewers may see the proposed model-free monitor as weak. The paper says so explicitly.
4. *Tripwire corollary vacuous on most benchmarks*; non-vacuous only on fine-step LQR (Fig. 5b). Stated in Discussion.
5. *Baselines simplified*: U-L/T-L are single-account versions of Giacobbe et al., without spatial kernels (S-L, their strongest). Reviewers from that group will object. Implement S-L before submission.
6. *Threat model*: trusted sensing and fixed certificate; an attacker that spoofs the monitor's input is excluded.
7. *LR-Mix requires known attack class and correct nominal*; model error raises false alarms (measured).

**Overclaiming risks.** Checked in claim_strength_audit.md; "first" hedged; T2 weakened relative to the plan; alpha/eps restricted to tight certificates.

**Figure readability.** All figures rendered and inspected; pass (figure_quality_audit.md).

**Compilation.** latexmk clean; 0 undefined references/citations; 1 overfull box of 1.06 pt.

**Citation verification.** 51 entries; 2 entries from memory need verification (PPO, PGD); 5 ICLR 2027 leads withheld (citation_todo.md).

**Venue compliance.** Body ~10.6 pages of 12; template untouched; anonymous.

**Fixes applied after the first audit pass.** Corrected T4 wording in abstract/intro; corrected e-detector ceiling; weakened RQ4 answer; redrew three figures; narrowed tables to remove overfull boxes; fixed indicator symbol and paragraph punctuation.
