"""Aggregate RQ CSVs over seeds: mean, std, n and a bootstrap 95% CI per
(case, monitor, attack). Writes <name>_summary.csv next to the input."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..metrics.statistics import bootstrap_ci

KEYS = {"rq2_vba_vs_alpha.csv": (["env", "cert", "attack", "monitor", "alpha"],
                                 ["pre_catch_given_viol", "vba", "alarm_rate", "viol_rate"]),
        "rq3_adaptive.csv": (["env", "cert", "attack", "monitor"],
                             ["pre_catch_given_viol", "vba", "viol_rate", "kl_mean"]),
        "rq4_trigger_delay.csv": (["env", "cert", "theta", "monitor"],
                                  ["false_alarm_pre", "det_rate", "delay_median", "vba"])}


def aggregate_dir(run_dir: str | Path) -> list[Path]:
    run_dir = Path(run_dir)
    out = []
    for name, (keys, vals) in KEYS.items():
        for prefix in ("", "SYNTHETIC_"):
            p = run_dir / f"{prefix}{name}"
            if not p.exists():
                continue
            df = pd.read_csv(p)
            label = df["synthetic_label"].iloc[0] if "synthetic_label" in df.columns and len(df) else None
            rows = []
            for k, g in df.groupby(keys):
                r = dict(zip(keys, k if isinstance(k, tuple) else (k,), strict=True))
                for v in vals:
                    x = g[v].dropna()
                    r[f"{v}_mean"] = x.mean() if len(x) else float("nan")
                    r[f"{v}_std"] = x.std(ddof=1) if len(x) > 1 else 0.0
                    lo, hi = bootstrap_ci(x) if len(x) > 1 else (float("nan"), float("nan"))
                    r[f"{v}_ci_lo"], r[f"{v}_ci_hi"] = lo, hi
                r["n_seeds"] = g["seed"].nunique()
                rows.append(r)
            s = pd.DataFrame(rows)
            if label is not None:
                s.insert(0, "synthetic_label", label)
            q = run_dir / f"{prefix}{name.replace('.csv', '_summary.csv')}"
            s.to_csv(q, index=False)
            out.append(q)
    return out
