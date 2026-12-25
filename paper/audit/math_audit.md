# Math audit

| Result | Statement (short) | Assumptions | Proof status | External results used | Possible gap / check | Too strong? | Revision made |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lemma 6.1 | h <= V | A1 | full proof (App. A.1) | optional stopping (classical) | none | no | proof included rather than cited only |
| Thm 6.2 (T1) | KL >= kl(q||h0) >= kl(q||eps); attained; h-transform minimal | A1, countable X | full proof | chain rule of KL over a partition; Doob h-transform (re-derived for chains) | KL may be infinite (handled); uses F_inf | no | "attained by h-transform" restricted to exact min log(1/h0); log(1/eps) attained iff V(x0)=h(x0) (plan said "attained" without this condition) |
| Lemma 6.3 | drift budget | A1, integrability | full proof | Doob decomposition | requires E_Q V(x_{t∧tau}) < inf (stated) | no | - |
| Thm 6.4 (T2) | silent violations <= K h0/alpha; VBA <= rho K eps/alpha | A1, kernel abs. continuity | full proof | Ville; optional stopping | plan's "violation before alarm <= K eps/alpha" is false in general (last step); split into (b) silent and (c) with one-step ratio rho | plan claim weakened | yes |
| Prop 6.5 | Direct = LR vs h-transform when V=h | A1 | full proof | - | none; numerically confirmed | no | - |
| Thm 6.6 (T3) | pathwise lower bounds on log-wealth | A1, A2 | full proof | log(1+u) >= u - u^2 (proved), concavity | absolute part needs lambda <= 1/(2 kappa-) | no | relative bets added (needed for non-vacuity on rough certificates) |
| Cor 6.7 | tripwire condition | A1, A2, c <= kappa_U | full proof | - | vacuous unless kappa- < (c-eps)/(2 log(|G|/alpha)); stated as limitation; non-vacuous only on fine-step LQR | no | limitation stated in body and Discussion |
| Thm 6.8 (T4) | P^h(T<inf) <= alpha/h0 | A1 | full proof (3 lines) | - | none | no | made precise: alpha/h(x0) in general, alpha/eps only for tight certificate (abstract and intro corrected) |
| Cor 6.9 | eps/alpha dichotomy, QV price | A1, A2, tight V | full proof | T3, T4 | regime between eps/kappa_U and eps unresolved (stated) | no | - |
| Thm 6.10 (T5) | ARL >= A; P(T<=n) <= n/A; delay bound; pre-violation probability | drift >= mu, |D| <= kappa, mu <= kappa | full proof | Shin et al. supermartingale property (re-derived) | ceiling remark corrected (sum of products) | no | horizon calibration (a) added because experiments use it |
| Prop 6.11 | DAB starvation | gamma in (0,1) | full proof | - | deterministic increment pattern; stochastic version only empirical | no | stated as deterministic |
| Remark (PAC) | add beta | - | sketch (union bound) | - | - | no | - |

Dimensional / constant checks: KL in nats (log base e) throughout; alpha, eps, h dimensionless probabilities; D, kappa in units of V (dimensionless); lambda in 1/V-units, so lambda*D dimensionless; Theta in V^2 units, consistent with QV. Delay bound 4 kappa^2 (log A + 1/2)/mu^2 has units of steps. Checked numerically: KL(P^h) = log(1/h0) to 4 decimals (Table 1); Cor. 6.7 on 907/907 paths.
