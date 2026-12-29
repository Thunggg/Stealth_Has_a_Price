"""Run one experiment stage into outputs/<run_id>/ with a run record."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from ..threat_model import ThreatModel
from ..utils.provenance import RunRecord
from ..utils.seeding import seed_everything
from . import (
    run_lqr2d,
    run_rq1,
    run_rq2,
    run_rq2b,
    run_rq3,
    run_rq3_ext,
    run_rq4,
    run_rq5,
    run_rq6,
)
from .common import LOG, Writer

REGISTRY = {"rq1": run_rq1.run, "rq2": run_rq2.run, "rq2b": run_rq2b.run, "rq3": run_rq3.run,
            "rq3_ext": run_rq3_ext.run, "rq4": run_rq4.run, "rq5": run_rq5.run,
            "rq6": run_rq6.run, "lqr2d": run_lqr2d.run}


def run_experiment(cfg: dict[str, Any], rqs: list[str], out_root: str | Path,
                   run_id: str | None = None) -> Path:
    """Runs the listed RQ drivers. ``cfg['result_type']`` must be
    'synthetic_smoke_test' or 'real_experiment'. A real_experiment run
    refuses configs that declare themselves synthetic."""
    result_type = cfg.get("result_type", "synthetic_smoke_test")
    if result_type == "real_experiment" and cfg.get("synthetic", False):
        raise ValueError("a config marked synthetic cannot produce a real_experiment record")
    tm = ThreatModel.from_config(cfg.get("threat_model"))
    tm.validate()
    seeds = list(cfg["experiment"]["seeds"])
    rec = RunRecord(config=copy.deepcopy(cfg), result_type=result_type, seeds=seeds)
    if run_id:
        rec.run_id = run_id
    out_dir = Path(out_root) / rec.run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    seed_everything(seeds[0])
    w = Writer(out_dir, synthetic=result_type == "synthetic_smoke_test")
    rec.config["threat_model_resolved"] = tm.to_dict()
    rec.solver = {"hitting_probability": "scipy.sparse.linalg.spsolve",
                  "path_kl": "value iteration, tol 1e-12", "certificate_check_tol": 1e-9}
    done = []
    try:
        for rq in rqs:
            if rq not in REGISTRY:
                raise KeyError(f"unknown experiment {rq}; choose from {sorted(REGISTRY)}")
            LOG.info("running %s -> %s", rq, out_dir)
            REGISTRY[rq](cfg, w)
            done.append(rq)
    finally:
        rec.outputs = w.files
        rec.env_steps = w.env_steps
        rec.config["completed_stages"] = done
        rec.finish(out_dir)
    return out_dir
