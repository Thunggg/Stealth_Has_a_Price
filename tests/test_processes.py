"""Benchmark chains (App. B): stochastic rows, absorbing structure, certificates."""
import numpy as np
import pytest

from stealth_emonitor.envs.chains import make_env, sample_path
from stealth_emonitor.envs.protect_adapter import load_protect_system
from stealth_emonitor.methods.certificates import (
    check_supermartingale,
    check_supermartingale_exact,
    decrease_bound,
    dilated_certificate,
    hitting_probability,
    kappa_U,
    pre_boundary,
)
from stealth_emonitor.utils.validation import check_kernel


def test_rows_stochastic(nav, lqr):
    for ch in (nav[0], lqr[0]):
        check_kernel(ch.nxt, ch.prob)
        assert np.allclose(ch.prob.sum(1), 1)
        assert not (ch.unsafe & ch.done).any()


def test_h_is_harmonic_and_bounded(nav):
    ch, h = nav
    assert h.min() >= 0 and h.max() <= 1
    assert np.all(h[ch.unsafe] == 1) and np.all(h[ch.done] == 0)
    off = ~ch.absorbing
    Ph = (ch.prob * h[ch.nxt]).sum(1)
    assert np.allclose(Ph[off], h[off], atol=1e-10)


def test_certificates_valid(nav, lqr):
    ch, h = nav
    assert check_supermartingale(ch, h) < 1e-9
    assert check_supermartingale(ch, dilated_certificate(ch, 1)) < 1e-9
    ch2, h2, V = lqr
    assert check_supermartingale(ch2, V) < 1e-9
    assert np.all(h2 <= V + 1e-12)          # Lemma 6.1


def test_invalid_certificate_detected(nav):
    ch, h = nav
    bad = h.copy()
    bad[ch.unsafe] = 0.5
    assert check_supermartingale(ch, bad) == np.inf
    worse = h * 0.5
    worse[ch.unsafe] = 1.0
    assert check_supermartingale(ch, worse) > 0


def test_exact_rational_check():
    from fractions import Fraction as F
    nxt = np.array([[0, 1], [1, 1], [2, 2]])
    prob = [[F(1, 2), F(1, 2)], [F(1), F(0)], [F(1), F(0)]]
    unsafe = np.array([False, True, False])
    absorbing = np.array([False, True, True])
    assert check_supermartingale_exact(nxt, prob, [F(1), F(1), F(0)], unsafe, absorbing)
    assert not check_supermartingale_exact(nxt, prob, [F(1, 4), F(1), F(0)], unsafe, absorbing)


def test_kappas_positive(lqr):
    ch, h, V = lqr
    assert decrease_bound(ch, V) > 0
    assert pre_boundary(ch).any()
    assert 0 < kappa_U(ch, V) <= 1


def test_feedback_loss_changes_kernel():
    kw = dict(env="lqr1d", kw=dict(n_bins=101, x_max=4.0, a=0.5, k=1.5, sigma=1.2, dt=0.01,
                                   unsafe_at=3.0, stop_rate=0.5))
    a = make_env(kw)
    kw["kw"]["feedback_loss"] = 0.2
    b = make_env(kw)
    assert hitting_probability(b)[b.x0] > hitting_probability(a)[a.x0]


def test_sample_path_terminates(nav, rng):
    ch, _ = nav
    p = sample_path(ch, ch.prob, 500, rng)
    assert ch.absorbing[p[-1]] or len(p) == 501


def test_protect_adapter_is_stub():
    with pytest.raises(NotImplementedError):
        load_protect_system("building")
