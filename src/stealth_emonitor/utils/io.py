"""Config loading and result writing."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

SYNTHETIC_LABEL = "synthetic smoke-test output, not a paper result"


def deep_update(base: dict[str, Any], upd: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in upd.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_update(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a YAML config. A key ``inherit: <file>`` (relative path) is merged
    first, so experiment configs only state what differs from default.yaml."""
    path = Path(path)
    cfg = yaml.safe_load(path.read_text()) or {}
    parent = cfg.pop("inherit", None)
    if parent:
        base = load_config(path.parent / parent)
        cfg = deep_update(base, cfg)
    return cfg


def write_csv(df: pd.DataFrame, path: str | Path, synthetic: bool) -> Path:
    """Write a result table. Synthetic smoke-test outputs get the label in
    the file name, so they can never be mistaken for paper results."""
    path = Path(path)
    if synthetic and "SYNTHETIC" not in path.name:
        path = path.with_name(f"SYNTHETIC_{path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path
