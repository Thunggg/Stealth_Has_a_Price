# Implementation gaps

| Gap | Affects | Status in code | What is needed |
|---|---|---|---|
| Building and Tanks benchmarks (PRoTECT, Wooding et al. 2026) | Table 6 rows 1-2 | `envs/protect_adapter.py` raises NotImplementedError | PRoTECT system definitions (dynamics, noise, SOS barrier coefficients) exported to the schema in `docs/data_format.md` |
| RQ6 neural certificate with PAC check (Remark 6.12) | Table 6 rows 3-4 | `run_rq6.fit_certificate` stub | choice of certificate learner; sample size and confidence beta from the draft's remark |
| RQ6 attacks on PPO (PGD, trigger poisoning, illusory) and monitors | RQ6 | `run_rq6.run_attacks_and_monitors` stub | Safety-Gymnasium, SB3, torch, GPU; attack implementations against the trained policies |
| BehaviorGuard baseline | RQ6 | stub in `baselines/external_wrappers.py` | released code; not verified to exist publicly |
| CUSUM on TD error | RQ6 | stub | trained TD value network for each target policy |
| Giacobbe et al. S-L spatial variant | optional baseline | stub | state partition and per-region loss bounds |
| Sound certificate check at paper scale | Def. 4.1 | float check (tol 1e-9) + exact rational check for small chains | interval arithmetic over the sparse kernel |
| Paper-size runs of RQ1-RQ5 | Tables 1-5, Fig. 4-5 | configs ready, not run locally (by instruction) | one CPU instance, `scripts/run_all_ec2.sh` |
| Comparison of regenerated vs scaffold CSVs | result integrity | procedure in `docs/reproducibility.md` | run after EC2 |
| Seeds | all RQs | 3 seeds (draft) | authors decide whether to raise to 5 |
| Stochastic version of Prop. 6.11 | RQ3 interpretation | only the deterministic statement is checked | theory, not code |
| ACM CCS 2027 artifact call details | ARTIFACT_APPENDIX.md | written from the generic ACM AE template | confirm badges, page limits and archive host when the call is published |
