#!/usr/bin/env python
"""Export real_experiment runs to the paper's file layout. Refuses any run
whose run_record.json is not result_type=real_experiment, and any synthetic file.
  python scripts/export_for_paper.py --input outputs/rq1 outputs/rq2 --paper-dir ../paper_copy
writes <paper-dir>/code/results/*.csv and <paper-dir>/tables/*.tex. Point
--paper-dir at a copy of the paper folder; without it, files go to ./paper_export/."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stealth_emonitor.cli import main  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", nargs="+", required=True)
    ap.add_argument("--paper-dir", default=None)
    ap.add_argument("--dest", default="paper_export")
    a = ap.parse_args()
    args = ["export", *a.input, "--dest", a.dest] + (["--paper-dir", a.paper_dir] if a.paper_dir else [])
    sys.exit(main(args))
