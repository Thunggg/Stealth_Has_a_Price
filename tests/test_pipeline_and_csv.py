"""Unit tests for CSV schema validation, seeding determinism, factory, PAC calibrator, and stats."""

import math
import tempfile
from pathlib import Path

import numpy as np
import pytest

from src.certs import PACCalibrator, clopper_pearson_ucb
from src.envs import ChainEnv
from src.eval import CSV_COLUMNS, bootstrap_ci, paired_wilcoxon, validate_csv, write_rows_atomic
from src.monitors import build_monitor


def _sample_row(**overrides):
    row = {
        "rq": "rq1",
        "env": "fine_S40",
        "seed": 101,
        "attack": "pgd_fast",
        "monitor": "Ratio-PAC",
        "alpha": 0.05,
        "eta_pac": 0.0015,
        "model_err_pct": 0,
        "t_burn": 0,
        "n_episodes": 200,
        "nominal_fpr": 0.02,
        "catch_before_hit": 0.99,
        "miss_before_alarm": 0.01,
        "unsafe_hit_rate": 0.80,
        "median_delay": 9.0,
        "mean_safety_margin": 0.42,
        "mean_kl_nats": 6.01,
        "p50_latency_ms": 0.05,
        "p99_latency_ms": 0.12,
    }
    row.update(overrides)
    return row


def test_csv_atomic_write_and_validation_rejects_bad_rows():
    with tempfile.TemporaryDirectory() as tmp:
        good_path = Path(tmp) / "ok.csv"
        write_rows_atomic(good_path, [_sample_row(), _sample_row(seed=102, median_delay=None)])
        res = validate_csv(good_path)
        assert res["valid"] is True and res["n_rows"] == 2

        # Verify LF line endings (no CRLF)
        raw = good_path.read_bytes()
        assert b"\r\n" not in raw

        # Out-of-range probability must fail
        bad_prob = Path(tmp) / "bad_prob.csv"
        write_rows_atomic(bad_prob, [_sample_row(nominal_fpr=1.25)])
        with pytest.raises(ValueError):
            validate_csv(bad_prob)

        # NaN value must fail
        bad_nan = Path(tmp) / "bad_nan.csv"
        write_rows_atomic(bad_nan, [_sample_row(mean_kl_nats=float("nan"))])
        with pytest.raises(ValueError):
            validate_csv(bad_nan)

        # Missing required column must fail at write time
        incomplete = _sample_row()
        incomplete.pop("p99_latency_ms")
        with pytest.raises(ValueError):
            write_rows_atomic(Path(tmp) / "missing.csv", [incomplete])
        assert len(CSV_COLUMNS) == 19


def test_deterministic_seeding_and_latency_metrics():
    env = ChainEnv(S=30, p_plus=0.45, p_minus=0.45)
    Q = env.make_tilted_attack(0.30)

    def run_once(seed: int):
        rng = np.random.default_rng(seed)
        mon = build_monitor("Ratio-CUSUM", alpha=0.05)
        states = np.full(100, 8, dtype=np.int64)
        mon.reset(100, v0=env.h[states])
        for _ in range(40):
            sp = env.step_batch(Q, states, rng)
            mon.step(states, sp, env.h[states], env.h[sp])
            states = sp
        return mon.log_score.copy(), mon.alarm_step.copy(), mon.latency_summary()

    s1, a1, lat1 = run_once(12345)
    s2, a2, lat2 = run_once(12345)
    assert np.allclose(s1, s2, atol=0.0)
    assert np.array_equal(a1, a2)
    assert lat1["p50_latency_ms"] >= 0.0
    assert lat1["p99_latency_ms"] >= lat1["p50_latency_ms"]
    assert lat2["mean_latency_ms"] >= 0.0


def test_all_config_monitors_instantiate_and_step():
    names = [
        "CertRatio-Naive",
        "DAB-ONS",
        "FixedGrid-Mix",
        "TD-CUSUM",
        "BehaviorGuard",
        "Ratio-PAC",
        "Local-T3",
        "Tempered-T2",
        "Ratio-CUSUM",
        "Grid-SR",
    ]
    x_t = np.zeros((8, 2))
    x_next = np.full((8, 2), 0.1)
    v_t = np.full(8, 0.05)
    v_next = np.full(8, 0.06)
    info = {
        "delta_local": np.full(8, 0.04),
        "log_lrs_step": np.zeros((8, 3)),
        "action": np.full((8, 2), 0.05),
    }
    for name in names:
        mon = build_monitor(name, alpha=0.05)
        mon.reset(8, v0=v_t)
        alarmed = mon.step(x_t, x_next, v_t, v_next, info=info)
        assert alarmed.shape == (8,) and alarmed.dtype == bool


def test_pac_calibrator_clopper_pearson_and_stats():
    ucb = clopper_pearson_ucb(0, 100, delta=0.05)
    assert math.isclose(ucb, 1.0 - (0.05 ** (1.0 / 100.0)), rel_tol=1e-6)

    rng = np.random.default_rng(7)
    defects = rng.normal(-0.02, 0.01, size=500)
    cal = PACCalibrator(quantile=0.99, delta_conf=0.05, finite_sample_adj=True)
    diag = cal.fit(defects)
    assert diag["eta_pac"] >= 0.0
    assert diag["cp_ucb_violation_rate"] <= 0.05 or diag["eta_pac"] == float(defects.max())

    m, lo, hi = bootstrap_ci([0.8, 0.85, 0.9, 0.88, 0.92], n_resamples=1000, seed=0)
    assert lo <= m <= hi
    w = paired_wilcoxon([1.0, 1.0, 1.0, 1.0, 1.0], [0.2, 0.3, 0.1, 0.4, 0.2])
    assert w["mean_diff"] > 0.5 and 0.0 <= w["pvalue"] <= 0.1
