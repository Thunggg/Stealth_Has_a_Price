#!/usr/bin/env python
"""Run one experiment config in stages:
  --stage prepare   build every benchmark and check its certificates
  --stage run       run the RQ drivers listed in the config (stages:) or --rq
  --stage evaluate  aggregate over seeds and draw previews (--run-dir)
Example: python scripts/run_experiment.py --config configs/rq3.yaml --stage run
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stealth_emonitor.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(["run", *sys.argv[1:]]))
