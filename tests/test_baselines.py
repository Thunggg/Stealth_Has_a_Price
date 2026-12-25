"""Baselines (Cao et al. 2026; Giacobbe et al. 2026), dummies and external stubs."""
import math

import numpy as np
import pytest

from stealth_emonitor.baselines import (
    DAB,
    EXTERNAL,
    TL,
    UL,
    Direct,
    ExternalBaselineUnavailable,
    NeverAlarm,
    RandomAlarm,
)
from stealth_emonitor.theory.bounds import dab_discounted_sums, starvation_sequence

T = np.array([True])


def test_direct_is_ratio():
    d = Direct()
    d.reset(1, np.array([0.1]))
    d.update(np.array([0.1]), np.array([0.4]), T)
    assert d.stat[0] == pytest.approx(math.log(4))


def test_dab_first_bet_zero_then_positive():
    d = DAB(gamma=0.92, U=100)
    d.reset(1, np.array([0.1]))
    assert d.lam[0] == 0
    d.update(np.array([0.1]), np.array([0.2]), T)
    assert d.stat[0] == 0                      # stake was 0 on the first step
    assert d.lam[0] == pytest.approx(min(0.1 / (0.01 + 1e-12), 100, 1 / 0.2))


def test_dab_starved_by_alternating_sequence():
    a, g = 0.05, 0.92
    d = DAB(gamma=g)
    d.reset(1, np.array([0.05]))
    V = 0.05
    for x in starvation_sequence(a, g, 40):
        if x > 0:
            assert d.lam[0] == 0
        d.update(np.array([V]), np.array([V + x]), T)
        V += x
    assert np.all(dab_discounted_sums(starvation_sequence(a, g, 40), g)[0::2] < 0)


def test_window_bets_bounded():
    for m in (UL(0.2, m=10), TL(0.2, temporal_scale=5.0)):
        m.reset(3, np.full(3, 0.1))
        rng = np.random.default_rng(0)
        V = np.full(3, 0.1)
        for _ in range(50):
            Vn = np.clip(V + rng.uniform(-0.2, 0.2, 3), 0, 1)
            m.update(V, Vn, np.ones(3, bool))
            V = Vn
            assert np.all((m.lam >= 0) & (m.lam <= 0.75 + 1e-12))
    assert UL(0.2).name == "U-L" and TL(0.2).name == "T-L"


def test_dummies():
    n = NeverAlarm()
    n.reset(2, np.zeros(2))
    n.update(np.zeros(2), np.ones(2), np.ones(2, bool))
    assert np.all(n.stat == 0)
    r = RandomAlarm(1.0)
    r.reset(2, np.zeros(2))
    r.update(np.zeros(2), np.ones(2), np.ones(2, bool))
    assert np.all(np.isinf(r.stat))


def test_external_stubs_raise():
    for cls in EXTERNAL.values():
        with pytest.raises(ExternalBaselineUnavailable):
            cls()
