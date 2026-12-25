"""Metrics on hand-built simulation outputs."""
import numpy as np
import pytest

from stealth_emonitor.metrics import bootstrap_ci, clopper_pearson, mean_std, summarise, sweep_alpha, trigger_metrics


def fake_out():
    # 4 paths: violate at 10 (alarm 5 -> caught), violate at 10 (alarm 12 -> missed),
    # violate at 8 (no alarm), safe (alarm 3 -> false alarm)
    return {"tau": np.array([10, 10, 8, -1]), "kl": np.array([1.0, 1.0, 1.0, 0.0]),
            "alarm_M": np.array([5, 12, -1, 3]),
            "runmax_M": np.array([5.0, 5.0, 0.5, 5.0]),
            "premax_M": np.array([5.0, 1.0, 0.5, np.nan])}


def test_summarise():
    r = summarise(fake_out(), ["M"])
    assert r["viol_rate"] == 0.75
    assert r["M|vba"] == 0.5
    assert r["M|pre_catch_given_viol"] == pytest.approx(1 / 3)
    assert r["M|alarm"] == 0.75
    assert r["M|silent"] == 0.5


def test_sweep_alpha_thresholds():
    rows = sweep_alpha(fake_out(), ["M"], [np.exp(-2.0)])
    r = rows[0]
    assert r["alarm_rate"] == 0.75                    # runmax >= 2 on paths 0,1,3
    assert r["pre_catch_given_viol"] == pytest.approx(1 / 3)
    assert r["vba"] == 0.5


def test_trigger_metrics():
    r = trigger_metrics(fake_out(), "M", nu=4)
    assert r["false_alarm_pre"] == 0.25
    assert r["det_rate"] == 0.5
    assert r["delay_median"] == pytest.approx(4.5)


def test_statistics():
    m, s = mean_std([1.0, 2.0, 3.0])
    assert (m, s) == (2.0, 1.0)
    lo, hi = clopper_pearson(0, 10)
    assert lo == 0 and 0.25 < hi < 0.35
    assert clopper_pearson(0, 0) == (0.0, 1.0)
    lo, hi = bootstrap_ci([1.0, 1.0, 1.0])
    assert lo == hi == 1.0
