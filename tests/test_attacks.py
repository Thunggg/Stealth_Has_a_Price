"""Attack kernels and adaptive attackers (Sec. 5.3)."""
import math

import numpy as np

from stealth_emonitor.attacks.adaptive import KLBudgetAttack, StarvationAttack, StaticAttack, TriggerAttack
from stealth_emonitor.attacks.kernels import (
    conditioned_on_safe,
    h_transform,
    path_kl,
    step_kl,
    tilt,
    violation_probability,
)
from stealth_emonitor.baselines import DAB
from stealth_emonitor.simulation import simulate
from stealth_emonitor.threat_model import ThreatModel


def test_h_transform_sure_violation_and_cost(nav):
    ch, h = nav
    q = h_transform(ch, h)
    assert violation_probability(ch, q) > 1 - 1e-9
    assert path_kl(ch, q) == np.float64(path_kl(ch, q))
    assert abs(path_kl(ch, q) - math.log(1 / h[ch.x0])) < 1e-6      # Eq. 1, Lemma 6.1


def test_conditioned_on_safe_avoids_U(nav):
    ch, h = nav
    q = conditioned_on_safe(ch, h)
    assert violation_probability(ch, q) < 1e-9


def test_tilt_zero_is_nominal_and_monotone(nav):
    ch, h = nav
    assert np.allclose(tilt(ch, h, 0.0), ch.prob)
    v = [violation_probability(ch, tilt(ch, h, t)) for t in (0, 2, 8)]
    assert v[0] < v[1] < v[2]


def test_step_kl_support():
    p = np.array([[0.5, 0.5]])
    assert step_kl(p, p)[0] == 0
    assert np.isinf(step_kl(np.array([[0.5, 0.5]]), np.array([[1.0, 0.0]]))[0])


def test_trigger_switch_time(nav):
    ch, h = nav
    q = tilt(ch, h, 4.0)
    a = TriggerAttack(ch.prob, q, nu=5, name="t")
    s = np.array([ch.x0])
    assert np.allclose(a.kernel(s, 4, []), ch.prob[s])
    assert np.allclose(a.kernel(s, 5, []), q[s])


def test_starvation_reads_target_stake(nav):
    ch, h = nav
    qp, qb = tilt(ch, h, 8.0), tilt(ch, h, -2.0)
    a = StarvationAttack(qp, qb, "DAB", "s")
    dab = DAB()
    dab.reset(2, np.full(2, h[ch.x0]))
    dab.lam = np.array([0.0, 1.0])
    s = np.array([ch.x0, ch.x0])
    k = a.kernel(s, 1, [dab])
    assert np.allclose(k[0], qp[ch.x0]) and np.allclose(k[1], qb[ch.x0])


def test_kl_budget_respected(nav):
    ch, h = nav
    budget = 0.5
    att = KLBudgetAttack(StaticAttack(h_transform(ch, h), "h"), ch.prob, budget)
    out = simulate(ch, h, att, [], B=200, H=200, rng=0)
    assert out["kl"].max() <= budget + 1e-12


def test_threat_model_validation():
    tm = ThreatModel.from_config({"alpha": 0.05, "foo": 1})
    tm.validate()
    assert tm.extra == {"foo": 1}
    import pytest
    with pytest.raises(ValueError):
        ThreatModel(can_spoof_sensor=True).validate()
