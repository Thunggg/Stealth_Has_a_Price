"""Fails if any output lacks a run record, if a real_experiment record lacks
provenance, or if a synthetic run writes an unlabelled file. Also scans the
repository for hard-coded result numbers in tables."""
import json

from conftest import ROOT

OUT = ROOT / "outputs"
NEED = ["run_id", "result_type", "code_version", "config", "seeds", "start_time", "end_time",
        "package_versions", "hardware"]


def _run_dirs():
    return [p for p in OUT.iterdir() if p.is_dir()] if OUT.exists() else []


def test_every_output_has_run_record():
    for f in OUT.rglob("*") if OUT.exists() else []:
        if f.is_file() and f.name != ".gitkeep":
            top = OUT / f.relative_to(OUT).parts[0]
            assert top.is_dir() and (top / "run_record.json").exists(), f"{f} has no run record"


def test_records_valid_and_labelled():
    for d in _run_dirs():
        rec = json.loads((d / "run_record.json").read_text())
        for k in NEED:
            assert k in rec, f"{d}: run record lacks {k}"
        assert rec["result_type"] in ("synthetic_smoke_test", "real_experiment")
        if rec["result_type"] == "real_experiment":
            assert rec["code_version"] and rec["config"].get("synthetic") is not True
            assert rec.get("env_steps", 0) > 0 or rec["outputs"], f"{d}: real run without outputs"
            assert not any("SYNTHETIC_" in o for o in rec["outputs"])
        else:
            for f in d.rglob("*"):
                if f.is_file() and f.suffix in (".csv", ".tex", ".png"):
                    assert f.name.startswith("SYNTHETIC_"), f"unlabelled synthetic file {f}"


def test_tables_are_not_hard_coded():
    """Configs hold design parameters only: no metric names with values."""
    bad = ("viol_rate:", "pre_catch:", "vba:", "false_alarm:", "delay_mean:", "alarm_rate:")
    for f in (ROOT / "configs").rglob("*.yaml"):
        txt = f.read_text()
        assert not any(b in txt for b in bad), f
