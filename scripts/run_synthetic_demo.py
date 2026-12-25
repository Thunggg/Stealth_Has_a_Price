#!/usr/bin/env python
"""Synthetic smoke test: tiny benchmarks, all RQ1-RQ5 drivers, aggregation,
plot previews and table previews. Every output is labelled
"synthetic smoke-test output, not a paper result". Runs in about a minute on a laptop."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from stealth_emonitor.experiments.aggregate import aggregate_dir  # noqa: E402
from stealth_emonitor.experiments.export_paper_data import build_tables  # noqa: E402
from stealth_emonitor.experiments.plot_previews import previews  # noqa: E402
from stealth_emonitor.experiments.runner import run_experiment  # noqa: E402
from stealth_emonitor.utils.io import load_config  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "configs" / "synthetic_demo.yaml"))
    ap.add_argument("--out", default=str(ROOT / "outputs"))
    ap.add_argument("--rq", nargs="+", default=["rq1", "rq2", "rq2b", "rq3", "rq4", "rq5"])
    a = ap.parse_args()
    cfg = load_config(a.config)
    if cfg.get("result_type") != "synthetic_smoke_test":
        print("run_synthetic_demo.py only runs synthetic_smoke_test configs", file=sys.stderr)
        return 2
    d = run_experiment(cfg, a.rq, a.out, run_id="synthetic_demo")
    files = aggregate_dir(d) + previews(d) + build_tables(d, d / "preview_results", d / "preview_tables",
                                                         synthetic=True)
    print(d)
    for f in files:
        print(" ", f.relative_to(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
