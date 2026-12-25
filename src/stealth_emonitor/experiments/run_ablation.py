"""Ablations (Sec. 7.6): thin wrapper over RQ5 parts, selected by config
configs/ablations/*.yaml (rq5.parts)."""
from __future__ import annotations

from pathlib import Path

from .runner import run_experiment


def main(cfg: dict, out_root: str | Path) -> Path:
    return run_experiment(cfg, ["rq5"], out_root)
