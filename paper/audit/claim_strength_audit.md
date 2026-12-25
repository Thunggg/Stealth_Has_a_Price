# Claim strength audit

| Word / claim | Location | Decision |
| --- | --- | --- |
| "first" (adaptive-attacker evaluation) | Intro contributions | weakened to "the first we are aware of within the literature we verified" |
| "for the first time" | not used | - |
| "optimal" | not used for our methods; "optimal stealthy attack" attributed to Patil et al. | kept with citation |
| "tight" | "tight certificate" = V(x0)=h(x0) (a definition), "the bound is tight when V=h" (proved: equality in T1) | justified |
| "exact" | KL of h-transform equals log(1/h0) (proved + computed); exact grid experiments (no sampling error in h, KL) | justified |
| "matching" | not used | - |
| "state-of-the-art", "superior", "universal" | not used ("universal portfolios" is a proper name) | - |
| "cannot be starved" (abstract) | proved: stakes independent of past increments (Prop 6.11); still pays QV price, stated | kept |
| "no monitor detects it with probability above alpha/eps" | abstract/intro | restricted to tight certificates; general alpha/h(x0) |
| "violation before alarm <= K eps/alpha" (plan T2) | Thm 6.4 | weakened: silent violations; VBA needs one-step ratio rho_k |
| "CC-Mix catches 70%" | abstract | measured on Nav-2D starvation, 3 seeds; stated with context |
| "pre-violation detection switching at eps/alpha ~ 1" | abstract | LQR switches between 1.1 and 0.56; Nav at smaller ratios; text says "approximately kappa_U" |
| "hard ceiling" for e-detectors | RQ4 | softened to "log-wealth ceiling"; statement corrected (sum of products) |
