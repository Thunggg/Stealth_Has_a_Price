# TODO

## Before the real runs (EC2)
- [ ] `pip install -e .[dev]`, `make test`, `make theory`.
- [ ] `bash scripts/run_all_ec2.sh 3` (RQ1-RQ5), then `make export` into a copy of the paper folder.
- [ ] Diff regenerated `rq*.csv` against the draft scaffold's `paper/code/results/` (docs/reproducibility.md); update `audits/result_integrity_audit.md` class (b) rows to "reproduced" or "differs".

## Missing components
- [ ] PRoTECT adapter for Building and Tanks (`envs/protect_adapter.py`); needs the system files.
- [ ] RQ6 stages 2-5: PAC neural certificate, PGD / trigger / illusory / starvation attacks on PPO, BehaviorGuard and CUSUM-TD wrappers.
- [ ] S-L spatial baseline of Giacobbe et al. (optional).
- [ ] Interval-arithmetic certificate check for paper-size chains.

## Author decisions
- [ ] Reword Sec. 7.7 "We have implemented the protocol": the certify and attack stages are stubs (see audits/plan_vs_draft_diff.md).
- [ ] Seeds: keep 3 or raise to 5.
- [ ] Optionally note in Sec. 5.2 that the lambda_0 = 1/kappa_- component lies outside the range of Thm 6.6(a) (valid, adds power only).
- [ ] Add Nav-3D cases to RQ3/RQ4 configs if wanted.

## Venue
- [ ] Check the ACM CCS 2027 call for papers and artifact call (badges, Open Science statement, archive host, page limits) and update ARTIFACT_APPENDIX.md.
- [ ] Upload `make anonymous-archive` output to an anonymous host and insert the link in the paper's Open Science section.
