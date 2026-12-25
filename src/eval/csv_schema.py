"""Standardized ISSTA CSV schema, atomic writer, and validator."""

from __future__ import annotations

import csv
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

CSV_COLUMNS: List[str] = [
    "rq",
    "env",
    "seed",
    "attack",
    "monitor",
    "alpha",
    "eta_pac",
    "model_err_pct",
    "t_burn",
    "n_episodes",
    "nominal_fpr",
    "catch_before_hit",
    "miss_before_alarm",
    "unsafe_hit_rate",
    "median_delay",
    "mean_safety_margin",
    "mean_kl_nats",
    "p50_latency_ms",
    "p99_latency_ms",
]

PROBABILITY_COLUMNS = (
    "alpha",
    "nominal_fpr",
    "catch_before_hit",
    "miss_before_alarm",
    "unsafe_hit_rate",
)

NON_NEGATIVE_COLUMNS = (
    "eta_pac",
    "model_err_pct",
    "t_burn",
    "n_episodes",
    "p50_latency_ms",
    "p99_latency_ms",
)


def write_rows_atomic(path: str | os.PathLike[str], rows: Sequence[Mapping[str, Any]]) -> Path:
    """Atomically write experiment rows with exact schema and LF line endings."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    for i, row in enumerate(rows):
        missing = [c for c in CSV_COLUMNS if c not in row]
        if missing:
            raise ValueError(f"Row {i} missing required CSV columns: {missing}")

    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.stem}_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                out = {}
                for c in CSV_COLUMNS:
                    val = row[c]
                    out[c] = "" if val is None else val
                writer.writerow(out)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise
    return target


def validate_csv(path: str | os.PathLike[str]) -> Dict[str, Any]:
    """Validate CSV schema, finiteness, and probability bounds."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"CSV file not found: {target}")

    with target.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != CSV_COLUMNS:
            raise ValueError(f"Invalid CSV header: got {reader.fieldnames}, expected {CSV_COLUMNS}")
        rows = list(reader)

    if len(rows) == 0:
        raise ValueError(f"CSV file has 0 data rows: {target}")

    for idx, row in enumerate(rows):
        for col in PROBABILITY_COLUMNS:
            raw = row[col]
            if raw == "":
                raise ValueError(f"Row {idx} column '{col}' is empty")
            val = float(raw)
            if not math.isfinite(val) or val < 0.0 or val > 1.0:
                raise ValueError(f"Row {idx} column '{col}' out of [0, 1]: {val}")

        for col in NON_NEGATIVE_COLUMNS:
            raw = row[col]
            if raw == "":
                raise ValueError(f"Row {idx} column '{col}' is empty")
            val = float(raw)
            if not math.isfinite(val) or val < 0.0:
                raise ValueError(f"Row {idx} column '{col}' must be finite >= 0: {val}")

        for col in ("mean_safety_margin", "mean_kl_nats", "median_delay"):
            raw = row[col]
            if raw == "":
                # Allowed only for median_delay when zero post-trigger detections occur
                if col == "median_delay":
                    continue
                raise ValueError(f"Row {idx} column '{col}' is empty")
            val = float(raw)
            if not math.isfinite(val):
                raise ValueError(f"Row {idx} column '{col}' is not finite: {val}")

    return {"path": str(target), "n_rows": len(rows), "valid": True}
