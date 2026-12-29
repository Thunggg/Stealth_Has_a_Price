"""Supplemental B2 / M1 experiment: continuous 2D stochastic LQR with pure-NumPy
neural barrier certificate and multi-sample conditional-expectation PAC calibration."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..baselines import DAB, Direct, WindowBetting
from ..envs.lqr2d import LQR2DEnv, SimpleNeuralCert
from ..methods.monitors import CCMix, LRMix, RatioCUSUM, RatioPAC, TemperedLRMix
from ..methods.pac_calibrator import calibrate_lqr_cert
from .common import LOG, Writer


def run(cfg: dict, w: Writer) -> None:
    rc = cfg.get("lqr2d", {})
    seeds = list(rc.get("seeds", [0, 1, 2, 3, 4]))
    B = int(rc.get("B", 500))
    H = int(rc.get("H", 120))
    alpha = float(rc.get("alpha", 0.05))
    thr = float(np.log(1.0 / alpha))
    u_mag = float(rc.get("attack_bias", 0.08))
    eps_err = float(rc.get("misspec_err", 0.15))

    rows: list[dict] = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        env = LQR2DEnv(sigma=float(rc.get("sigma", 0.07)), R_U=float(rc.get("R_U", 1.60)))
        cert = SimpleNeuralCert(rng, hidden=32).fit(env, rng, steps=450, mc_samples=8)
        cal_info = calibrate_lqr_cert(
            env, cert, rng, n_cal=1200, mc_samples=32,
            quantile=0.99, delta_conf=0.01, finite_sample_adj=True,
        )
        eta = float(cal_info["eta_pac"])
        min_vu = float(cal_info["min_V_on_unsafe"])
        eps_hat = float(cal_info["V_at_origin"])

        # Estimate empirical decrease bound km on clean rollouts for fixed-grid / window baselines
        x_probe = env.sample_initial(rng, 256)
        km_list = []
        for _ in range(30):
            xn = env.step_batch(x_probe, rng)
            km_list.append(cert.value(xn) - cert.value(x_probe))
            x_probe = xn
        km = float(max(0.02, np.quantile(np.maximum(-np.concatenate(km_list), 0.0), 0.995) * 1.1))

        # Consistent declared mismatch radius err=eps_err across all scenarios (no oracle scenario toggle)
        scenarios = [
            ("nominal", env.A_cl, 0.0, eps_err),
            ("radial_bias", env.A_cl, u_mag, eps_err),
            ("misspec_nom", (1.0 - eps_err) * env.A_cl, 0.0, eps_err),
        ]
        for sname, A_hat, bias, err in scenarios:
            mons = [
                Direct(), DAB(), WindowBetting(km), CCMix(km), CCMix(km, name="CC-Mix-clip"),
                RatioPAC(eta_pac=eta), RatioCUSUM(eta_pac=eta, n_cal=H),
            ]
            # Vectorized LR-Mix & TemperedLRMix for continuous Gaussian kernel
            atk_biases = np.array([[u_mag, 0.0], [0.0, u_mag], [-u_mag, 0.0], [0.0, -u_mag]], dtype=np.float64)
            logl_lr = np.zeros((B, len(atk_biases)), dtype=np.float64)
            logl_tlr = np.zeros((B, len(atk_biases)), dtype=np.float64)

            x = env.sample_initial(rng, B)
            v0 = cert.value(x)
            for m in mons:
                m.reset(B, v0)
            vp = v0.copy()
            alive = ~env.is_unsafe(x)
            tau = np.full(B, -1, dtype=int)
            alarm = {m.name: np.full(B, -1, dtype=int) for m in mons}
            alarm["LR-Mix"] = np.full(B, -1, dtype=int)
            alarm["TemperedLR-Mix"] = np.full(B, -1, dtype=int)

            for t in range(1, H + 1):
                if not alive.any():
                    break
                w.env_steps += int(alive.sum())
                u_atk = env.radial_attack(x, bias) if bias > 0.0 else None
                x_new = env.step_batch(x, rng, u_atk=u_atk)
                xn = np.where(alive[:, None], x_new, x)
                vn = cert.value(xn)
                vn_clip = np.maximum(vn, vp - km)

                for m in mons:
                    m.update(vp, vn_clip if m.name == "CC-Mix-clip" else vn, alive)

                step_llr, kappa_step = env.tempered_t2_step_terms(x, xn, A_hat, atk_biases, err)
                logl_lr = np.where(alive[:, None], logl_lr + step_llr, logl_lr)
                logl_tlr = np.where(alive[:, None], logl_tlr + (step_llr - kappa_step), logl_tlr)
                lr_stat = _lme(logl_lr)
                tlr_stat = _lme(logl_tlr)

                newly_unsafe = alive & env.is_unsafe(xn)
                tau = np.where(newly_unsafe & (tau < 0), t, tau)
                for m in mons:
                    alarm[m.name] = np.where(alive & (m.stat >= thr) & (alarm[m.name] < 0), t, alarm[m.name])
                alarm["LR-Mix"] = np.where(alive & (lr_stat >= thr) & (alarm["LR-Mix"] < 0), t, alarm["LR-Mix"])
                alarm["TemperedLR-Mix"] = np.where(alive & (tlr_stat >= thr) & (alarm["TemperedLR-Mix"] < 0), t, alarm["TemperedLR-Mix"])

                x = xn
                vp = vn
                alive = alive & ~env.is_unsafe(x)

            viol = tau > 0
            for mname, al in alarm.items():
                pre = float(((al > 0) & (al < tau) & viol).sum() / max(int(viol.sum()), 1)) if viol.any() else np.nan
                rows.append({
                    "env": "lqr2d", "seed": seed, "scenario": sname, "monitor": mname,
                    "viol_rate": float(viol.mean()),
                    "alarm_rate": float((al > 0).mean()),
                    "pre_catch_given_viol": pre,
                    "eta_pac": eta, "eps_hat": eps_hat, "min_v_unsafe": min_vu,
                })
        LOG.info("lqr2d seed=%d eta=%.4f eps=%.4f min_V_U=%.4f", seed, eta, eps_hat, min_vu)

    w.csv(pd.DataFrame(rows), "lqr2d_results.csv")


def _lme(x: np.ndarray) -> np.ndarray:
    mx = x.max(axis=1, keepdims=True)
    return mx.squeeze(1) + np.log(np.mean(np.exp(x - mx), axis=1))
