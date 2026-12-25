"""A rerun with the same config and seed reproduces smoke-test outputs bit for bit."""
import hashlib

from conftest import ROOT

from stealth_emonitor.experiments.runner import run_experiment
from stealth_emonitor.utils.io import load_config


def digest(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.glob("SYNTHETIC_*.csv"))}


def test_bit_for_bit(tmp_path):
    cfg = load_config(ROOT / "configs/synthetic_demo.yaml")
    cfg["experiment"]["seeds"] = [0]
    a = run_experiment(cfg, ["rq2", "rq3"], tmp_path / "a", run_id="x")
    b = run_experiment(cfg, ["rq2", "rq3"], tmp_path / "b", run_id="x")
    da, db = digest(a), digest(b)
    assert da and da == db


def test_seed_changes_output(tmp_path):
    cfg = load_config(ROOT / "configs/synthetic_demo.yaml")
    cfg["experiment"]["seeds"] = [0]
    a = run_experiment(cfg, ["rq3"], tmp_path / "a", run_id="x")
    cfg["experiment"]["seeds"] = [1]
    b = run_experiment(cfg, ["rq3"], tmp_path / "b", run_id="x")
    assert digest(a) != digest(b)
