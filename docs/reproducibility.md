# Reproducibility

- Seeds: `experiment.seeds` in the config; each simulation uses `numpy.random.default_rng(seed)`; `seed_everything` also seeds `random`, `PYTHONHASHSEED` and torch if present.
- Determinism: `tests/test_reproducibility.py` reruns RQ2 and RQ3 smoke configs and compares sha256 digests of every output CSV (bit for bit).
- Run records: every run writes `outputs/<run_id>/run_record.json` (see docs/data_format.md).
- Result types: `synthetic_smoke_test` (configs with `synthetic: true`, labelled outputs) or `real_experiment`. `export_for_paper.py` refuses anything else.

## Comparing regenerated results with the draft
After the EC2 run:
```
python - <<'PY'
import pandas as pd, numpy as np
for f in ["rq1_kl_vs_violation", "rq2_vba_vs_alpha", "rq2b_qv_vs_catch", "rq3_adaptive", "rq4_trigger_delay", "rq5_ablations"]:
    a = pd.read_csv(f"<paper>/code/results/{f}.csv"); b = pd.read_csv(f"outputs/{f.split('_')[0]}/{f}.csv")
    num = a.select_dtypes("number").columns
    print(f, a.shape == b.shape, float(np.nanmax(np.abs(a[num].values - b[num].values))) if a.shape == b.shape else "shape differs")
PY
```
Simulated results use the same RNG consumption as the scaffold, so identical seeds should give identical CSVs up to floating-point library differences. Record the outcome in `audits/result_integrity_audit.md`.
