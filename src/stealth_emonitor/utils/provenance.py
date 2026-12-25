"""Run records (Section 10 of the implementation prompt).

Every run directory under outputs/ contains run_record.json with the resolved
config, seeds, package versions, hardware, timing, solver settings and a
``result_type`` that is exactly ``synthetic_smoke_test`` or ``real_experiment``.
"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RESULT_TYPES = ("synthetic_smoke_test", "real_experiment")


def _code_hash(root: Path) -> str:
    """git commit if available, otherwise a content hash of the package source."""
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                             text=True, timeout=5)
        if out.returncode == 0 and out.stdout.strip():
            return "git:" + out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    h = hashlib.sha256()
    for p in sorted(Path(__file__).resolve().parents[1].rglob("*.py")):
        h.update(p.read_bytes())
    return "sha256:" + h.hexdigest()[:16]


def _versions() -> dict[str, str]:
    import importlib.metadata as md

    out = {"python": platform.python_version()}
    for pkg in ("numpy", "scipy", "pandas", "gymnasium", "torch", "stable-baselines3"):
        try:
            out[pkg] = md.version(pkg)
        except md.PackageNotFoundError:
            pass
    return out


@dataclass
class RunRecord:
    config: dict[str, Any]
    result_type: str
    seeds: list[int]
    run_id: str = field(default_factory=lambda: time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
    start_time: float = field(default_factory=time.time)
    end_time: float | None = None
    outputs: list[str] = field(default_factory=list)
    env_steps: int = 0
    solver: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.result_type not in RESULT_TYPES:
            raise ValueError(f"result_type must be one of {RESULT_TYPES}")

    def finish(self, out_dir: Path) -> Path:
        self.end_time = time.time()
        rec = {
            "run_id": self.run_id,
            "result_type": self.result_type,
            "code_version": _code_hash(Path(__file__).resolve().parents[3]),
            "config": self.config,
            "seeds": self.seeds,
            "package_versions": _versions(),
            "hardware": {"machine": platform.machine(), "processor": platform.processor(),
                         "system": platform.system()},
            "start_time": self.start_time,
            "end_time": self.end_time,
            "solver_settings": self.solver,
            "env_steps": self.env_steps,
            "outputs": self.outputs,
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "run_record.json"
        path.write_text(json.dumps(rec, indent=2, default=str))
        return path


def read_record(run_dir: str | Path) -> dict[str, Any]:
    return json.loads((Path(run_dir) / "run_record.json").read_text())
