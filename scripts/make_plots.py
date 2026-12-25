#!/usr/bin/env python
"""Matplotlib previews of a run directory (the paper itself uses PGFPlots on
the exported CSVs). Synthetic runs give labelled SYNTHETIC_ previews.
Usage: python scripts/make_plots.py --input outputs/<run_id> [--output outputs/<run_id>/plots]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stealth_emonitor.cli import main  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", default=None)
    a = ap.parse_args()
    args = ["previews", a.input] + (["--output", a.output] if a.output else [])
    sys.exit(main(args))
