"""Security metrics (Sec. 4, Def. 4.3; Sec. 7.1).

VBA (violation before alarm) = Q(tau < infinity, T >= tau): the path enters U
and the monitor has not alarmed strictly before tau. Pre-catch | violation =
fraction of violating paths with an alarm strictly before tau.
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np


def violated(out: dict) -> np.ndarray:
    return out["tau"] > 0


def caught_before(out: dict, name: str) -> np.ndarray:
    a, tau = out["alarm_" + name], out["tau"]
    return (a > 0) & (a < tau) & (tau > 0)


def summarise(out: dict, monitor_names: Sequence[str]) -> dict:
    tau = out["tau"]
    viol = tau > 0
    res = {"viol_rate": float(viol.mean()), "kl_mean": float(out["kl"].mean())}
    for n in monitor_names:
        a = out["alarm_" + n]
        cb = (a > 0) & (a < tau) & viol
        res[f"{n}|alarm"] = float((a > 0).mean())
        res[f"{n}|vba"] = float((viol & ~cb).mean())
        res[f"{n}|silent"] = float((viol & ((a < 0) | (a > tau))).mean())
        res[f"{n}|pre_catch_given_viol"] = float(cb.sum() / max(viol.sum(), 1))
    return res


def sweep_alpha(out: dict, monitor_names: Sequence[str], alphas: Iterable[float]) -> list[dict]:
    """Re-threshold one simulation at several alpha: alarm iff the evidence
    process ever reaches log(1/alpha); a violation is caught iff it does so
    strictly before tau. Valid because every monitor statistic is
    alpha-independent."""
    rows = []
    tau = out["tau"]
    viol = tau > 0
    for n in monitor_names:
        rm, pm = out["runmax_" + n], out["premax_" + n]
        for a in alphas:
            thr = np.log(1.0 / a)
            caught = viol & (np.nan_to_num(pm, nan=-np.inf) >= thr)
            rows.append(dict(monitor=n, alpha=a,
                             alarm_rate=float((rm >= thr).mean()),
                             viol_rate=float(viol.mean()),
                             pre_catch_given_viol=float(caught.sum() / max(viol.sum(), 1)),
                             vba=float((viol & ~caught).mean())))
    return rows


def trigger_metrics(out: dict, name: str, nu: int) -> dict:
    """RQ4: false alarm before nu, detection rate nu <= T <= H, all-alarm delay, and strict pre-violation delay (nu <= T < tau)."""
    a, tau = out["alarm_" + name], out["tau"]
    pre = (a > 0) & (a < nu)
    post = a >= nu
    viol = tau > 0
    vba = viol & ~((a > 0) & (a < tau))
    d = (a - nu)[post]
    pre_post = post & ((~viol) | (a < tau))
    d_pre = (a - nu)[pre_post]
    return dict(false_alarm_pre=float(pre.mean()), det_rate=float(post.mean()),
                delay_mean=float(d.mean()) if len(d) else float("nan"),
                delay_median=float(np.median(d)) if len(d) else float("nan"),
                pre_delay_median=float(np.median(d_pre)) if len(d_pre) else float("nan"),
                n_pre=int(pre_post.sum()),
                vba=float(vba.mean()), viol_rate=float(viol.mean()))
