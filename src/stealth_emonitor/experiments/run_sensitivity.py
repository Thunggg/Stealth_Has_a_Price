"""Sensitivity sweeps over one config key (configs/sensitivity/*.yaml).

A sensitivity config has
  sensitivity: {key: "envs.lqr.starve.push", values: [10, 20, 40], rq: rq3}
and runs the RQ once per value, each in its own run directory."""
from __future__ import annotations

import copy
from pathlib import Path

from .runner import run_experiment


def set_key(cfg: dict, dotted: str, value) -> dict:
    out = copy.deepcopy(cfg)
    d = out
    parts = dotted.split(".")
    for p in parts[:-1]:
        d = d[p]
    if parts[-1] not in d:
        raise KeyError(dotted)
    d[parts[-1]] = value
    return out


def main(cfg: dict, out_root: str | Path) -> list[Path]:
    s = cfg["sensitivity"]
    dirs = []
    for v in s["values"]:
        c = set_key(cfg, s["key"], v)
        c["sensitivity_value"] = v
        dirs.append(run_experiment(c, [s["rq"]], out_root))
    return dirs
