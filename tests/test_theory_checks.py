"""Numerical checks of every quantitative statement of Sec. 6 (see
audits/math_to_code_audit.md). A failure is a possible paper inconsistency."""
import math

import numpy as np
import pytest

from stealth_emonitor.theory import bounds as tb
from stealth_emonitor.theory.checks import CHECKS


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_theory_check(check):
    r = check()
    assert r["passed"], r


def test_binary_kl_closed_forms():
    assert tb.binary_kl(0.3, 0.3) == pytest.approx(0)
    assert tb.binary_kl(1.0, 0.1) == pytest.approx(math.log(10))
    assert tb.binary_kl(0.0, 0.1) == pytest.approx(math.log(1 / 0.9))
    assert np.isinf(tb.binary_kl(0.5, 0.0))


def test_t1_monotone_in_q():
    v = [tb.t1_lower_bound(q, 0.05) for q in (0.01, 0.05, 0.2, 0.6, 1.0)]
    assert v[0] == v[1] == 0 and v[2] < v[3] < v[4]
    assert v[4] == pytest.approx(tb.t1_sure_violation(0.05))


def test_t3_requires_small_lambda():
    with pytest.raises(ValueError):
        tb.t3_fixed_lambda_lb(10.0, 0.1, 0.1, 0.2)


def test_tripwire_theta_and_t5():
    th = tb.tripwire_theta(lam=0.5 / 0.061, c=0.94, eps=0.163, alpha=0.05)
    assert th > 0
    assert tb.tripwire_caught(0.5 / 0.061, 0.94, 0.163, 0.05, qv=th * 0.9)
    assert tb.t5_delay_bound(100, 0.1, 1.0) == pytest.approx(400 * (math.log(100) + 0.5))
    assert tb.t5_optimal_lambda(0.1, 1.0) == pytest.approx(0.05)
    assert tb.t4_alarm_bound(0.01, 0.1) == pytest.approx(0.1)
    assert tb.dichotomy_regime(0.01, 0.05) == "certificate_protects"
    assert tb.t2_silent_bound(0.01, 0.05, 3) == pytest.approx(0.6)
