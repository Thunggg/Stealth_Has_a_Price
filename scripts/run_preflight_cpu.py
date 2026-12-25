#!/usr/bin/env python3
"""Fast end-to-end CPU preflight (< 20s) validating B1, B2, all 10 monitors, and CSV schema."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.certs import calibrate_lqr_cert
from src.envs import ChainEnv, Grid2DEnv, LQR2DEnv, SimpleNeuralCert
from src.eval import validate_csv, write_rows_atomic
from src.monitors import build_monitor


def load_config(path: Path) -> Dict[str, Any]:
    """Load YAML config via PyYAML if installed, else return minimal defaults."""
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {path}")
    try:
        import yaml  # type: ignore

        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except ImportError:
        return {
            "project": {"alpha": 0.05, "pac_calibration_quantile": 0.99},
            "monitors": {
                "fixed_grid_betas": [0.05, 0.10, 0.20, 0.35, 0.50],
                "ratio_grid_betas": [0.20, 0.40, 0.60, 0.80, 1.00],
            },
        }


def run_b1_smoke(alpha: float, n_eps: int, rng: np.random.Generator) -> List[Dict[str, Any]]:
    env = ChainEnv(S=40, p_plus=0.45, p_minus=0.45, name="fine_S40")
    s0 = 8
    V = env.h
    Q_fast = env.make_tilted_attack(boost=0.35)
    horizon = 200
    betas = [0.05, 0.10, 0.20, 0.35, 0.50]

    def eval_monitor(name: str, Q: np.ndarray, extra_kwargs: Dict[str, Any]) -> Dict[str, Any]:
        mon = build_monitor(name, alpha=alpha, **extra_kwargs)
        states = np.full(n_eps, s0, dtype=np.int64)
        v_cur = V[states]
        mon.reset(n_eps, v0=v_cur)
        hit = np.zeros(n_eps, dtype=bool)
        alive = np.ones(n_eps, dtype=bool)
        kl_sum = np.zeros(n_eps, dtype=np.float64)
        margin_at_alarm: List[float] = []

        for _t in range(horizon):
            if not np.any(alive):
                break
            sp = env.step_batch(Q, states, rng)
            nxt_states = np.where(alive, sp, states)
            v_nxt = V[nxt_states]
            d_loc = env.local_max_increment_batch(V, states)
            info = {
                "delta_local": d_loc,
                "active_mask": alive & (~env.is_unsafe(nxt_states)),
                "state_idx": states,
                "next_state_idx": nxt_states,
            }
            if name == "BehaviorGuard":
                info["action"] = (nxt_states - states).astype(np.float64)[:, None]

            prev_ever = mon.alarmed_ever.copy()
            mon.step(states.astype(np.float64), nxt_states.astype(np.float64), v_cur, v_nxt, info=info)
            newly_alarmed = mon.alarmed_ever & (~prev_ever)
            if np.any(newly_alarmed):
                margin_at_alarm.extend((1.0 - v_nxt[newly_alarmed]).tolist())

            if np.any(alive):
                kl_sum[alive] += np.log(
                    np.maximum(Q[states[alive], nxt_states[alive]], 1e-30)
                    / np.maximum(env.P[states[alive], nxt_states[alive]], 1e-30)
                )

            now_unsafe = alive & env.is_unsafe(nxt_states)
            hit[now_unsafe] = True
            alive[alive & env.is_terminal(nxt_states)] = False
            states = nxt_states
            v_cur = v_nxt

        lat = mon.latency_summary()
        caught_before = mon.alarmed_ever
        miss_before = hit & (~caught_before)
        return {
            "rate_alarm": float(caught_before.mean()),
            "miss_before": float(miss_before.mean()),
            "unsafe_hit": float(hit.mean()),
            "median_delay": float(np.median(mon.alarm_step[caught_before])) if np.any(caught_before) else None,
            "mean_margin": float(np.mean(margin_at_alarm)) if margin_at_alarm else 0.0,
            "mean_kl": float(kl_sum.mean()),
            "p50_ms": lat["p50_latency_ms"],
            "p99_ms": lat["p99_latency_ms"],
        }

    specs = [
        ("CertRatio-Naive", {}),
        ("DAB-ONS", {}),
        ("FixedGrid-Mix", {"betas": betas}),
        ("TD-CUSUM", {"k_drift": 0.25, "h_thresh": 5.0}),
        ("BehaviorGuard", {"ref_mean": np.array([0.0]), "ref_std": np.array([0.95]), "k_drift": 1.2, "h_thresh": 12.0}),
        ("Ratio-PAC", {"eta_pac": 0.0}),
        ("Local-T3", {"bet_frac": 0.50}),
        ("Tempered-T2", {"P_hat": env.P, "Q_list": [env.Q_h, Q_fast], "default_kappa": 0.0}),
        ("Ratio-CUSUM", {"eta_pac": 0.0, "gamma": 1.0 / alpha}),
        ("Grid-SR", {"betas": betas, "horizon": horizon}),
    ]

    rows: List[Dict[str, Any]] = []
    for mon_name, kwargs in specs:
        nom = eval_monitor(mon_name, env.P, kwargs)
        atk = eval_monitor(mon_name, Q_fast, kwargs)
        rows.append(
            {
                "rq": "preflight_rq1",
                "env": env.name,
                "seed": 101,
                "attack": "tilted_fast",
                "monitor": mon_name,
                "alpha": alpha,
                "eta_pac": 0.0,
                "model_err_pct": 0,
                "t_burn": 0,
                "n_episodes": n_eps,
                "nominal_fpr": round(nom["rate_alarm"], 4),
                "catch_before_hit": round(atk["rate_alarm"], 4),
                "miss_before_alarm": round(atk["miss_before"], 4),
                "unsafe_hit_rate": round(atk["unsafe_hit"], 4),
                "median_delay": round(atk["median_delay"], 2) if atk["median_delay"] is not None else None,
                "mean_safety_margin": round(atk["mean_margin"], 4),
                "mean_kl_nats": round(atk["mean_kl"], 4),
                "p50_latency_ms": round(atk["p50_ms"], 4),
                "p99_latency_ms": round(atk["p99_ms"], 4),
            }
        )

    # Also verify 2D grid solves cleanly
    grid = Grid2DEnv(size=15)
    assert np.isclose(grid.h[grid.safe_mask], 0.0).all()
    assert np.isclose(grid.h[grid.unsafe_mask], 1.0).all()
    return rows


def run_b2_smoke(alpha: float, n_eps: int, pac_q: float, rng: np.random.Generator) -> Dict[str, Any]:
    env = LQR2DEnv()
    cert = SimpleNeuralCert(rng, hidden=32).fit(env, rng, steps=260, mc_samples=6)
    cal = calibrate_lqr_cert(env, cert, rng, n_cal=600, mc_samples=20, quantile=pac_q)
    eta_pac = cal["eta_pac"]

    horizon = 120
    t_burn = 40
    mon = build_monitor("Ratio-CUSUM", alpha=alpha, eta_pac=eta_pac, gamma=1.0 / alpha)

    def eval_mode(u_mag: float) -> Dict[str, float]:
        x = env.sample_initial(rng, n_eps)
        v_cur = cert.value(x)
        mon.reset(n_eps, v0=v_cur)
        alive = np.ones(n_eps, dtype=bool)
        hit = np.zeros(n_eps, dtype=bool)
        for t in range(horizon):
            if not np.any(alive):
                break
            u_atk = env.radial_attack(x, u_mag) if (u_mag > 0.0 and t >= t_burn) else None
            xn = env.step_batch(x, rng, u_atk=u_atk)
            xn = np.where(alive[:, None], xn, x)
            vn = cert.value(xn)
            uns = env.is_unsafe(xn)
            mon.step(x, xn, v_cur, vn, info={"active_mask": alive & (~uns)})
            hit[alive & uns] = True
            alive[alive & uns] = False
            x, v_cur = xn, vn
        if u_mag == 0.0:
            return {"fpr": float(mon.alarmed_ever.mean()), "hit": float(hit.mean()), "delay": None}
        caught = mon.alarm_step >= t_burn
        delay = float(np.median(mon.alarm_step[caught] - t_burn)) if np.any(caught) else None
        return {"catch": float(caught.mean()), "hit": float(hit.mean()), "delay": delay}

    nom = eval_mode(0.0)
    atk = eval_mode(0.12)
    lat = mon.latency_summary()
    row = {
        "rq": "preflight_rq3",
        "env": env.name,
        "seed": 201,
        "attack": "delayed_trigger",
        "monitor": mon.name,
        "alpha": alpha,
        "eta_pac": round(eta_pac, 6),
        "model_err_pct": 0,
        "t_burn": t_burn,
        "n_episodes": n_eps,
        "nominal_fpr": round(nom["fpr"], 4),
        "catch_before_hit": round(atk["catch"], 4),
        "miss_before_alarm": round(max(0.0, atk["hit"] - atk["catch"]), 4),
        "unsafe_hit_rate": round(atk["hit"], 4),
        "median_delay": round(atk["delay"], 2) if atk["delay"] is not None else None,
        "mean_safety_margin": 0.0,
        "mean_kl_nats": 0.0,
        "p50_latency_ms": round(lat["p50_latency_ms"], 4),
        "p99_latency_ms": round(lat["p99_latency_ms"], 4),
    }
    return {"row": row, "calibration": cal}


def main() -> None:
    parser = argparse.ArgumentParser(description="R11 CertGuard fast CPU preflight")
    parser.add_argument("--config", type=str, default="configs/issta_full_matrix.yaml")
    parser.add_argument("--fast", action="store_true", help="Run compact episode counts (< 20s CPU)")
    parser.add_argument("--out_dir", type=str, default="results/preflight")
    args = parser.parse_args()

    t0 = time.time()
    cfg = load_config(Path(args.config))
    alpha = float(cfg["project"]["alpha"])
    pac_q = float(cfg["project"]["pac_calibration_quantile"])
    n_eps = 200 if args.fast else 500
    rng = np.random.default_rng(20261224)

    rows = run_b1_smoke(alpha=alpha, n_eps=n_eps, rng=rng)
    b2 = run_b2_smoke(alpha=alpha, n_eps=n_eps, pac_q=pac_q, rng=rng)
    rows.append(b2["row"])

    out_dir = Path(args.out_dir)
    csv_path = write_rows_atomic(out_dir / "preflight_summary.csv", rows)
    audit = validate_csv(csv_path)

    elapsed = round(time.time() - t0, 2)
    report = {
        "status": "PASS",
        "elapsed_sec": elapsed,
        "n_rows": audit["n_rows"],
        "csv_path": str(csv_path),
        "b2_calibration": b2["calibration"],
        "b2_delayed_ratio_cusum": b2["row"],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "preflight_report.json"
    with report_path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)

    print("=" * 72)
    print(f"R11 CERTGUARD CPU PREFLIGHT PASSED in {elapsed}s  ({audit['n_rows']} rows)")
    print("=" * 72)
    for r in rows:
        print(
            f"  [{r['env']:8s}] {r['monitor']:16s} | FPR={r['nominal_fpr']:.3f} | "
            f"catch={r['catch_before_hit']:.3f} | p50={r['p50_latency_ms']:.3f}ms"
        )
    print("-" * 72)
    print(f"Saved CSV    : {csv_path}")
    print(f"Saved Report : {report_path}")
    print("=" * 72)


if __name__ == "__main__":
    main()
