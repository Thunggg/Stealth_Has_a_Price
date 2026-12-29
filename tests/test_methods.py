"""Alg. 1 (stealth budget), Alg. 2 (CC-Mix) and the e-monitors (Sec. 5)."""
import math

import numpy as np
import pytest

from stealth_emonitor.attacks.kernels import h_transform
from stealth_emonitor.methods.monitors import CCMix, EDetector, FixedLambda, LRMix
from stealth_emonitor.methods.stealth_budget import log_inverse, stealth_budget_map


def test_budget_map(nav):
    ch, h = nav
    sb = stealth_budget_map(h, ch)
    assert np.all(sb.beta_h >= sb.beta_V - 1e-12)          # Lemma 6.1: log(1/h) >= log(1/V)
    assert np.all(sb.beta_V[ch.unsafe] == 0)
    assert np.isinf(sb.beta_h[ch.done]).all()
    assert np.allclose(sb.P_h.sum(1)[h > 0], 1)
    assert log_inverse(np.array([0.0]))[0] == np.inf


def test_ccmix_grid_eq2_eq3():
    m = CCMix(0.5)
    assert m.G == 8
    assert np.allclose(m.lams, [2, 1, 0.5, 0.25, 0.125])     # kappa_-^{-1} 2^{-j}
    assert np.allclose(m.rhos, [1, 0.5, 0.25])


def test_ccmix_hand_computed_step():
    km = 0.5
    m = CCMix(km, n_abs=1, rel_grid=(1.0,))
    m.reset(1, np.array([0.2]))
    m.update(np.array([0.2]), np.array([0.3]), np.array([True]))
    # bets: lambda = 2 (abs) and 1/0.2 = 5 (rel); D = 0.1
    expect = math.log(0.5 * (1 + 2 * 0.1) + 0.5 * (1 + 5 * 0.1))
    assert m.stat[0] == pytest.approx(expect)


def test_ccmix_impossible_decrease_alarms():
    m = CCMix(0.1)
    m.reset(2, np.array([0.5, 0.5]))
    m.update(np.array([0.5, 0.5]), np.array([0.2, 0.45]), np.array([True, True]))
    assert np.isinf(m.stat[0]) and np.isfinite(m.stat[1])   # Alg. 2 line 2


def test_ccmix_grid_size_helper():
    assert CCMix(0.3, n_grid=1).G == 1
    assert CCMix(0.3, n_grid=8).G == 8
    assert CCMix(0.3, n_grid=16).G == 16


def test_inactive_steps_frozen():
    m = FixedLambda(1.0, 0.5)
    m.reset(1, np.array([0.1]))
    m.update(np.array([0.1]), np.array([0.4]), np.array([False]))
    assert m.stat[0] == 0


def test_fixed_lambda_cap():
    assert FixedLambda(100.0, 0.25).lam == pytest.approx(2.0)


def test_lrmix_is_likelihood_ratio(nav):
    ch, h = nav
    q = h_transform(ch, h)
    lr = LRMix(ch.prob, [q])
    s = np.array([ch.x0])
    m = np.array([0])
    lr.reset(1, h[s])
    lr.update(h[s], h[ch.nxt[s, m]], np.array([True]), (s, m))
    assert lr.stat[0] == pytest.approx(math.log(q[ch.x0, 0] / ch.prob[ch.x0, 0]))


def test_lrmix_requires_kernels(nav):
    with pytest.raises(ValueError):
        LRMix(nav[0].prob, [])


def test_edetector_sr_recursion():
    e = EDetector(1.0, n_grid=1, kind="SR", n_cal=1)
    e.reset(1, np.array([0.1]))
    for d in (0.5, 0.5):
        e.update(np.array([0.1]), np.array([0.1 + d]), np.array([True]))
    # R1 = (1+0)(1.5) = 1.5; R2 = (1+1.5)(1.5) = 3.75
    assert e.stat[0] == pytest.approx(math.log(3.75))
    with pytest.raises(ValueError):
        EDetector(1.0, kind="bogus")


def test_ccmix_zero_prev_guard():
    m = CCMix(0.5, n_abs=1, rel_grid=(1.0,))
    m.reset(2, np.array([0.0, 0.0]))
    m.update(np.array([0.0, 0.0]), np.array([0.1, 0.0]), np.array([True, True]))
    # Alg. 2 line 6: V(x_{t-1}) == 0 & D > 0 alarms immediately; V == 0 & D == 0 sets r = 0
    assert np.isinf(m.stat[0]) and m.flagged[0]
    assert np.isfinite(m.stat[1]) and m.stat[1] == pytest.approx(0.0) and not m.flagged[1]


def test_ccmix_boundary_decrease_no_nan():
    km = 0.5
    m = CCMix(km)
    m.reset(1, np.array([0.8]))
    # D = -km exactly is legal under Assumption 2; j=0 hits 1 + (1/km)*(-km) == 0 -> clamped cleanly
    m.update(np.array([0.8]), np.array([0.8 - km]), np.array([True]))
    assert np.isfinite(m.stat[0])
    assert not m.flagged[0]


def test_ccmix_nonuniform_weights():
    km = 0.5
    w = [0.5 / 7.0] * 5 + [0.5] + [0.5 / 7.0] * 2
    m = CCMix(km, weights=w)
    m.reset(1, np.array([0.2]))
    m.update(np.array([0.2]), np.array([0.4]), np.array([True]))
    assert np.isfinite(m.stat[0]) and m.stat[0] > 0.0
