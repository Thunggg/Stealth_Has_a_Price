"""Unit tests for TemperedLRMix (P2-1), RatioPAC/RatioCUSUM, and latency benchmarking (P2-3)."""
import numpy as np

from stealth_emonitor.attacks.adaptive import StaticAttack
from stealth_emonitor.attacks.kernels import h_transform, tilt
from stealth_emonitor.envs.chains import lqr_1d
from stealth_emonitor.methods.certificates import cosh_barrier, decrease_bound, hitting_probability
from stealth_emonitor.methods.monitors import (
    CCMix,
    LRMix,
    RatioCUSUM,
    RatioPAC,
    TemperedLRMix,
    tv_tempering_kappa,
)
from stealth_emonitor.metrics.latency import benchmark_monitors
from stealth_emonitor.metrics.metrics import sweep_alpha
from stealth_emonitor.simulation import simulate


def test_tempered_lrmix_controls_fa_under_feedback_loss():
    kw = dict(n_bins=401, x_max=4.0, a=0.5, k=1.5, sigma=1.2, dt=0.002,
              unsafe_at=3.0, stop_rate=0.5, feedback_loss=0.0)
    nom = lqr_1d(**kw)
    true = lqr_1d(**{**kw, "feedback_loss": 0.20})
    h = hitting_probability(nom)
    V = cosh_barrier(nom, 1.2, 0.5, unsafe_at=3.0)
    qs = [h_transform(nom, h), tilt(nom, V, 10.0)]

    lr = LRMix(nom.prob, qs)
    kappa = tv_tempering_kappa(nom.prob, qs, delta=0.20, true_prob=true.prob)
    tlr = TemperedLRMix(nom.prob, qs, kappa_step=kappa)

    out_nom = simulate(true, V, StaticAttack(true.prob, "nominal'"), [lr, tlr], B=400, H=2000, rng=0)
    r_lr = sweep_alpha(out_nom, [lr.name], [0.05])[0]
    r_tlr = sweep_alpha(out_nom, [tlr.name], [0.05])[0]

    assert r_lr["alarm_rate"] > 0.05, f"Expected LRMix FA > 0.05, got {r_lr['alarm_rate']}"
    assert r_tlr["alarm_rate"] <= 0.05, f"Expected TemperedLRMix FA <= 0.05, got {r_tlr['alarm_rate']}"

    out_att = simulate(true, V, StaticAttack(qs[0], "h-transform"), [tlr], B=200, H=2000, rng=1)
    r_att = sweep_alpha(out_att, [tlr.name], [0.05])[0]
    assert r_att["pre_catch_given_viol"] > 0.8


def test_ratio_pac_and_cusum_and_latency():
    ch = lqr_1d(n_bins=51, x_max=4.0, a=0.5, k=1.5, sigma=1.2, dt=0.01, unsafe_at=3.0, stop_rate=0.5)
    h = hitting_probability(ch)
    km = decrease_bound(ch, h)
    mons = [CCMix(km), RatioPAC(eta_pac=1e-3), RatioCUSUM(eta_pac=1e-3, n_cal=10)]
    out = simulate(ch, h, StaticAttack(h_transform(ch, h), "h-transform"), mons, B=50, H=500, rng=2)
    for m in mons:
        assert np.all(np.isfinite(out["runmax_" + m.name]) | np.isposinf(out["runmax_" + m.name]))

    df = benchmark_monitors(mons, batch_sizes=(1, 100), n_steps=50)
    assert set(df["B"]) == {1, 100}
    assert (df["p50_ms"] >= 0.0).all()
    assert (df["p99_ms"] >= df["p50_ms"]).all()
