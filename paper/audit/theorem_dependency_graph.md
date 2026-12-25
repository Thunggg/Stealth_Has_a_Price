# Theorem dependency graph

A1 (certificate) -> Lemma 6.1 -> Thm 6.2 (T1) -> Prop 6.5, Thm 6.8 (T4)
A1 -> Lemma 6.3 (drift budget) [motivation, no downstream proof use]
Lemma 6.1 -> Thm 6.4 (T2)
A2 (decrease bound) -> Thm 6.6 (T3) -> Cor 6.7 -> Cor 6.9; Thm 6.6 -> Thm 6.10 (T5, via log(1+u) >= u-u^2) ; Thm 6.6 -> Prop 6.11 (CC-Mix part)
Thm 6.8 + Cor 6.7 -> Cor 6.9 (dichotomy, QV price)
Experiments: T1 -> RQ1 (Table 1, Fig. 4); T4/Cor 6.9 -> RQ2 (Fig. 5a, Table 2); Cor 6.7 -> RQ2b (Fig. 5b); T2/Prop 6.5 -> RQ2/RQ3 (LR-Mix, Direct identity); Prop 6.11 -> RQ3 (Table 3), RQ5b; T5 -> RQ4 (Table 4); Thm 6.6(c) log|G| -> RQ5a.
Figure: figures/fig_theory_dependencies.tex (Fig. 6, appendix).
