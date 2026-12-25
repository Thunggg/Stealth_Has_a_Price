import json
import subprocess
import sys

from conftest import ROOT

from stealth_emonitor.cli import main


def test_help():
    r = subprocess.run([sys.executable, "-m", "stealth_emonitor.cli", "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "run" in r.stdout


def test_check_certificates(capsys):
    assert main(["check-certificates", "--config", str(ROOT / "configs/synthetic_demo.yaml")]) == 0
    rows = [json.loads(x) for x in capsys.readouterr().out.splitlines()]
    assert all(r["valid"] for r in rows) and len(rows) >= 6


def test_budget(capsys):
    assert main(["budget", "--config", str(ROOT / "configs/synthetic_demo.yaml"), "--env", "nav2d"]) == 0
    r = json.loads(capsys.readouterr().out.splitlines()[0])
    assert r["beta_h_x0"] >= r["beta_V_x0"] - 1e-12


def test_run_prepare_and_small_run(tmp_path):
    cfg = str(ROOT / "configs/synthetic_demo.yaml")
    assert main(["run", "--config", cfg, "--stage", "prepare", "--rq", "rq1"]) == 0
    assert main(["run", "--config", cfg, "--rq", "rq1", "--out", str(tmp_path), "--run-id", "t"]) == 0
    assert (tmp_path / "t" / "run_record.json").exists()
    assert (tmp_path / "t" / "SYNTHETIC_rq1_kl_vs_violation.csv").exists()
    assert main(["run", "--config", cfg, "--stage", "evaluate", "--run-dir", str(tmp_path / "t")]) == 0


def test_export_refuses_synthetic(tmp_path):
    cfg = str(ROOT / "configs/synthetic_demo.yaml")
    main(["run", "--config", cfg, "--rq", "rq1", "--out", str(tmp_path), "--run-id", "s"])
    assert main(["export", str(tmp_path / "s"), "--dest", str(tmp_path / "exp")]) == 3
    assert not (tmp_path / "exp" / "results" / "rq1_kl_vs_violation.csv").exists()


def test_rq6_refuses_without_dependencies(tmp_path, monkeypatch):
    import pytest

    from stealth_emonitor.experiments.run_rq6 import RQ6Unavailable
    monkeypatch.setattr("stealth_emonitor.experiments.run_rq6.check_dependencies", lambda: ["safety_gymnasium"])
    with pytest.raises(RQ6Unavailable):
        main(["run", "--config", str(ROOT / "configs/synthetic_demo.yaml"), "--rq", "rq6",
              "--out", str(tmp_path), "--run-id", "r6"])


def test_theory_checks_cli_writes_record(tmp_path):
    assert main(["theory-checks", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "theory_checks" / "run_record.json").exists()
    assert (tmp_path / "theory_checks" / "theory_checks.json").exists()


def test_scripts_section16(tmp_path):
    cfg = str(ROOT / "configs/synthetic_demo.yaml")
    main(["run", "--config", cfg, "--rq", "rq1", "--out", str(tmp_path), "--run-id", "p"])
    r = subprocess.run([sys.executable, str(ROOT / "scripts/make_plots.py"), "--input", str(tmp_path / "p"),
                        "--output", str(tmp_path / "p" / "plots")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "p" / "plots" / "SYNTHETIC_preview_rq1.png").exists()
    r = subprocess.run([sys.executable, str(ROOT / "scripts/export_for_paper.py"), "--input", str(tmp_path / "p"),
                        "--paper-dir", str(tmp_path / "paper_copy")], capture_output=True, text=True)
    assert r.returncode == 3 and not (tmp_path / "paper_copy" / "code" / "results").exists()


def test_export_code_path_on_tiny_run(tmp_path):
    """Exercises the export code path. The run below is a tiny pipeline run
    in a temporary directory, deleted after the test; it is not a paper result."""
    from stealth_emonitor.experiments.export_paper_data import export
    from stealth_emonitor.experiments.runner import run_experiment
    from stealth_emonitor.utils.io import load_config
    cfg = load_config(ROOT / "configs/synthetic_demo.yaml")
    cfg.update(result_type="real_experiment", synthetic=False)
    cfg["experiment"]["seeds"] = [0]
    d = run_experiment(cfg, ["rq1", "rq2"], tmp_path, run_id="tiny")
    files = export([d], tmp_path / "x", paper_dir=tmp_path / "paper_copy")
    names = {f.name for f in files}
    assert {"rq1_kl_vs_violation.csv", "rq2_vba_vs_alpha.csv", "rq1_rows.tex", "main_results_rows.tex",
            "plot_rq2_nav2d-h_CC-Mix-8.csv"} <= names
    assert (tmp_path / "paper_copy" / "code" / "results" / "rq1_map_h.csv").exists()
