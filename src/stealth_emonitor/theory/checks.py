"""Theory checks (Sec. 6) on small chains. Exact checks use linear solves and
value iteration; Monte-Carlo checks compare a Clopper-Pearson lower
confidence bound with the theorem's upper bound, so they can only fail if
the theorem (or the code) is wrong, up to the stated 1% error probability.

Each check returns {name, statement, kind, passed, detail}.
"""
from __future__ import annotations

import math
from typing import Any, Callable

import numpy as np

from ..attacks.adaptive import StaticAttack
from ..attacks.kernels import h_transform, path_kl, tilt, violation_probability
from ..baselines import DAB, Direct
from ..envs.chains import grid_nav, lqr_1d
from ..methods.certificates import (
    check_supermartingale,
    cosh_barrier,
    decrease_bound,
    dilated_certificate,
    hitting_probability,
    kappa_U,
)
from ..methods.monitors import CCMix, EDetector, FixedLambda, LRMix
from ..metrics.statistics import clopper_pearson
from ..simulation import simulate
from . import bounds as tb

CL = 0.99  # confidence level of MC checks


def _small_nav():
    ch = grid_nav(2, width=15, p_goal=0.8, lava=[[11, 13], [1, 3]])   # h0 ~ 0.04
    return ch, hitting_probability(ch)


def _small_lqr():
    ch = lqr_1d(n_bins=201, x_max=4.0, a=0.5, k=1.5, sigma=1.2, dt=0.01, unsafe_at=3.0, stop_rate=0.5)
    return ch, hitting_probability(ch), cosh_barrier(ch, 1.2, 0.5, unsafe_at=3.0)


def _res(name, statement, kind, passed, **detail) -> dict[str, Any]:
    return dict(name=name, statement=statement, kind=kind, passed=bool(passed), detail=detail)


def check_lemma61() -> dict:
    ch, h = _small_nav()
    Vd = dilated_certificate(ch, 1)
    ok = check_supermartingale(ch, h) < 1e-9 and check_supermartingale(ch, Vd) < 1e-9
    gap = float((h - Vd).max())
    return _res("lemma_6_1", "h <= V for every certificate V", "exact", ok and gap <= 1e-9,
                max_h_minus_V=gap)


def check_t1() -> dict:
    ch, h = _small_nav()
    h0 = float(h[ch.x0])
    kl_h = path_kl(ch, h_transform(ch, h), ch.x0)
    rows, ok = [], abs(kl_h - math.log(1 / h0)) < 1e-6
    Vd = dilated_certificate(ch, 1)
    for th in (1, 4, 16):
        q = tilt(ch, Vd, th)
        qa = violation_probability(ch, q, ch.x0)
        kl = path_kl(ch, q, ch.x0)
        bh = tb.t1_lower_bound(qa, h0)
        bv = tb.t1_lower_bound(qa, float(Vd[ch.x0]))
        rows.append((th, qa, kl, bh, bv))
        ok &= kl >= bh - 1e-9 and bh >= bv - 1e-12
    return _res("thm_6_2_T1", "KL(Q||P) >= kl(q||h0) >= kl(q||eps); h-transform attains log(1/h0)",
                "exact", ok, kl_htransform=kl_h, log_inv_h0=math.log(1 / h0), tilts=rows)


def check_lemma63() -> dict:
    ch, h = _small_nav()
    Vd = dilated_certificate(ch, 1)
    eps = float(Vd[ch.x0])
    rows, ok = [], True
    for th in (2, 8):
        q = tilt(ch, Vd, th)
        for n in (20, 80):
            lhs = tb.expected_positive_drift(ch, q, Vd, n)
            rhs = tb.drift_budget_lower(tb.violation_by_n(ch, q, n), eps)
            rows.append((th, n, lhs, rhs))
            ok &= lhs >= rhs - 1e-9
    return _res("lemma_6_3", "E_Q[sum d_s^+] >= Q(tau <= n) - eps", "exact", ok, rows=rows)


def check_prop65(seed: int = 0) -> dict:
    ch, h = _small_nav()
    qh = h_transform(ch, h)
    d, lr = Direct(), LRMix(ch.prob, [qh])
    out = simulate(ch, h, StaticAttack(qh, "h"), [d, lr], B=400, H=200, rng=seed)
    same = np.array_equal(out["alarm_Direct"], out["alarm_" + lr.name])
    diff = float(np.nanmax(np.abs(out["runmax_Direct"] - out["runmax_" + lr.name])))
    return _res("prop_6_5", "with V = h, Direct statistic = likelihood ratio dP^h/dP", "simulation",
                same and diff < 1e-6, max_abs_diff_logstat=diff)


def check_t3_pathwise(seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    km, B, n = 0.2, 500, 300
    V0 = np.full(B, 0.05)
    lam = 0.5 / km
    f = FixedLambda(lam, km)
    cc = CCMix(km)
    f.reset(B, V0)
    cc.reset(B, V0)
    V = V0.copy()
    worst_a = worst_b = worst_c = np.inf
    rel_logw = np.zeros((B, len(cc.rhos)))
    for _ in range(n):
        d = rng.uniform(-km, km, B)
        Vn = np.clip(V + d, 1e-6, None)
        d = Vn - V
        active = np.ones(B, bool)
        f.update(V, Vn, active)
        cc.update(V, Vn, active)
        rel_logw += np.log1p(cc.rhos[None] * (d / V)[:, None])
        V = Vn
        worst_a = min(worst_a, float((f.stat - (lam * (V - V0) - lam ** 2 * f.qv)).min()))
        worst_b = min(worst_b, float((rel_logw - cc.rhos[None] * np.log(V / V0)[:, None]).min()))
        ok_l = cc.lams[cc.lams <= 0.5 / km + 1e-12]       # Thm 6.6(c) uses lambda_j <= 1/(2 kappa_-)
        absb = ok_l[None] * (V - V0)[:, None] - ok_l[None] ** 2 * cc.qv[:, None]
        comps = np.concatenate([absb, cc.rhos[None] * np.log(V / V0)[:, None]], 1)
        worst_c = min(worst_c, float((cc.stat - (comps.max(1) - math.log(cc.G))).min()))
    ok = worst_a >= -1e-9 and worst_b >= -1e-9 and worst_c >= -1e-9
    return _res("thm_6_6_T3", "pathwise lower bounds (a), (b), (c) of the tripwire theorem", "simulation",
                ok, min_slack_a=worst_a, min_slack_b=worst_b, min_slack_c=worst_c)


def check_t2a(seed: int = 0, alpha: float = 0.1) -> dict:
    ch, h = _small_nav()
    qs = [h_transform(ch, h), tilt(ch, h, 4.0)]
    lr = LRMix(ch.prob, qs)
    B = 2000
    out = simulate(ch, h, StaticAttack(ch.prob, "nominal"), [lr], B=B, H=200, alpha=alpha, rng=seed)
    k = int((out["alarm_" + lr.name] > 0).sum())
    lo, _ = clopper_pearson(k, B, CL)
    return _res("thm_6_4a_T2", "LR-Mix false alarm under P <= alpha", "monte_carlo", lo <= alpha,
                alarms=k, B=B, cp_lower=lo, bound=alpha)


def check_t2b(seed: int = 0, alpha: float = 0.3) -> dict:
    ch, h = _small_nav()
    qs = [h_transform(ch, h), tilt(ch, h, 4.0)]
    lr = LRMix(ch.prob, qs)
    B, h0, ok, rows = 2000, float(h[ch.x0]), True, []
    for k_idx, q in enumerate(qs):
        out = simulate(ch, h, StaticAttack(q, f"q{k_idx}"), [lr], B=B, H=300, alpha=alpha, rng=seed + k_idx)
        tau, a = out["tau"], out["alarm_" + lr.name]
        silent = int(((tau > 0) & ((a < 0) | (a > tau))).sum())
        lo, _ = clopper_pearson(silent, B, CL)
        bnd = tb.t2_silent_bound(h0, alpha, len(qs))
        rows.append((k_idx, silent, lo, bnd))
        ok &= lo <= bnd
    return _res("thm_6_4b_T2", "silent violations <= K h0 / alpha", "monte_carlo", ok, rows=rows)


def check_t4(seed: int = 0) -> dict:
    ch, h = _small_nav()
    h0 = float(h[ch.x0])
    alpha = h0 / 4
    qh = h_transform(ch, h)
    km = decrease_bound(ch, h)
    mons = [Direct(), CCMix(km)]
    B = 3000
    out = simulate(ch, h, StaticAttack(qh, "h"), mons, B=B, H=300, alpha=alpha, rng=seed)
    ok, rows = True, []
    for m in mons:
        k = int((out["alarm_" + m.name] > 0).sum())
        lo, _ = clopper_pearson(k, B, CL)
        rows.append((m.name, k, lo, tb.t4_alarm_bound(alpha, h0)))
        ok &= lo <= tb.t4_alarm_bound(alpha, h0)
    return _res("thm_6_8_T4", "P^h(alarm) <= alpha / h0 for every level-alpha monitor", "monte_carlo",
                ok, rows=rows)


def check_t5a(seed: int = 0, alpha: float = 0.1) -> dict:
    ch, h, V = _small_lqr()
    km = decrease_bound(ch, V)
    n = 300
    sr = EDetector(km, kind="SR", n_cal=n)
    cu = EDetector(km, kind="CUSUM", n_cal=n)
    B = 1000
    out = simulate(ch, V, StaticAttack(ch.prob, "nominal"), [sr, cu], B=B, H=n, alpha=alpha, rng=seed)
    a_sr, a_cu = out["alarm_e-SR"], out["alarm_e-CUSUM"]
    k = int((a_sr > 0).sum())
    lo, _ = clopper_pearson(k, B, CL)
    cusum_later = bool(np.all((a_cu < 0) | ((a_sr > 0) & (a_cu >= a_sr))))
    return _res("thm_6_10a_T5", "P(T <= n) <= n/A with A = n/alpha; CUSUM alarms no earlier than SR",
                "monte_carlo", lo <= tb.t5_false_alarm_bound(n, n / alpha) and cusum_later,
                alarms=k, cp_lower=lo, bound=tb.t5_false_alarm_bound(n, n / alpha), cusum_not_earlier=cusum_later)


def check_prop611() -> dict:
    a, g, n = 0.05, 0.92, 200
    d = tb.starvation_sequence(a, g, n)
    S = tb.dab_discounted_sums(d, g)
    idx = np.arange(0, n, 2)
    closed = -g ** (idx + 1) * a
    ok_s = np.allclose(S[idx], closed)
    dab = DAB(gamma=g)
    V0 = 0.05
    dab.reset(1, np.array([V0]))
    V = V0
    stakes_on_push, maxw = [], 0.0
    for x in d:
        if x > 0:
            stakes_on_push.append(float(dab.lam[0]))
        Vn = V + x
        dab.update(np.array([V]), np.array([Vn]), np.array([True]))
        V = Vn
        maxw = max(maxw, float(dab.stat[0]))
    ok = ok_s and max(stakes_on_push) == 0.0 and maxw <= 1e-12
    return _res("prop_6_11", "starvation: S_{2i-1} = -gamma^{2i-1} a, zero DAB stake on pushes, wealth <= 1",
                "exact", ok, max_stake_on_push=max(stakes_on_push), max_log_wealth=maxw,
                V_rise=float(V - V0), predicted_rise=(1 - g) * a * (n // 2))


def check_cor67(seed: int = 0) -> dict:
    """Uses the fine-step LQR of RQ2b (dt = 2.5e-4), where Theta > 0."""
    ch = lqr_1d(n_bins=2401, x_max=4.0, a=0.5, k=1.5, sigma=1.2, dt=2.5e-4, unsafe_at=3.0, stop_rate=0.5)
    V = cosh_barrier(ch, 1.2, 0.5, unsafe_at=3.0)
    km = decrease_bound(ch, V)
    cl = kappa_U(ch, V)
    eps = float(V[ch.x0])
    alpha = 0.05
    lam = 0.5 / km
    theta = tb.tripwire_theta(lam, cl, eps, alpha, 1)
    n_sel = n_caught = 0
    for i, th in enumerate((20.0, 40.0)):
        mon = FixedLambda(lam, km)
        out = simulate(ch, V, StaticAttack(tilt(ch, V, th), "t"), [mon], B=150, H=6000, alpha=alpha,
                       rng=seed + i, c_level=cl)
        pm = np.nan_to_num(out["premax_" + mon.name], nan=-np.inf)
        sel = (out["tau"] > 0) & (out["hit_c"] > 0) & (out["qv_at_c"] <= theta)
        n_sel += int(sel.sum())
        n_caught += int((pm[sel] >= math.log(1 / alpha)).sum())
    return _res("cor_6_7", "every violating path with QV_{sigma_c} <= Theta is caught before tau",
                "simulation", n_caught == n_sel, theta=theta, kappa_minus=km,
                n_paths_below_theta=n_sel, n_caught=n_caught,
                note="vacuous if no path falls below theta")


CHECKS: list[Callable[[], dict]] = [check_lemma61, check_t1, check_lemma63, check_prop65, check_t2a,
                                    check_t2b, check_t3_pathwise, check_cor67, check_t4, check_t5a,
                                    check_prop611]


def run_all() -> list[dict]:
    return [c() for c in CHECKS]
