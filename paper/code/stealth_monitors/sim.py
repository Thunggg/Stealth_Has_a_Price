"""Vectorised simulation of B trajectories under an (adaptive) attack, with a
set of monitors running in parallel on the same paths."""
import numpy as np
from .attacks import step_kl


class StaticAttack:
    def __init__(self, q, name):
        self.q, self.name = q, name

    def kernel(self, s, t, monitors):
        return self.q[s]


class SwitchAttack:
    """Nominal until trigger time nu, then kernel q (backdoor trigger)."""

    def __init__(self, p, q, nu, name):
        self.p, self.q, self.nu, self.name = p, q, nu, name

    def kernel(self, s, t, monitors):
        return self.q[s] if t >= self.nu else self.p[s]


class StarvationAttack:
    """Monitor-aware attacker: pushes (kernel q_push) only on steps where the
    target monitor's next stake is zero, and retreats (kernel q_back)
    whenever the monitor would bet. Requires target.stake_positive()."""

    def __init__(self, q_push, q_back, target_name, name):
        self.qp, self.qb, self.tn, self.name = q_push, q_back, target_name, name

    def kernel(self, s, t, monitors):
        tgt = [m for m in monitors if m.name == self.tn][0]
        bet = tgt.stake_positive()
        return np.where(bet[:, None], self.qb[s], self.qp[s])


def simulate(chain, V, attack, monitors, B=2000, H=400, alpha=0.05, rng=None,
             c_level=None, record_paths=0):
    rng = np.random.default_rng(rng)
    s = np.full(B, chain.x0)
    V0 = np.full(B, V[chain.x0])
    for m in monitors:
        m.reset(B, V0)
    thr = np.log(1.0 / alpha)
    tau = np.full(B, -1)
    alarm = {m.name: np.full(B, -1) for m in monitors}
    kl = np.zeros(B)
    qv = np.zeros(B)
    qv_at_c = np.full(B, np.nan)
    hit_c = np.full(B, -1)
    runmax = {m.name: np.zeros(B) for m in monitors}
    premax_tau = {m.name: np.full(B, np.nan) for m in monitors}
    alive = ~chain.absorbing[s]
    paths = [s[:record_paths].copy()] if record_paths else None
    cum = None
    for t in range(1, H + 1):
        if not alive.any():
            break
        q = attack.kernel(s, t, monitors)                  # (B, M)
        p = chain.prob[s]
        kl += np.where(alive, step_kl(q, p), 0.0)
        cum = np.cumsum(q, 1)
        u = rng.random(B)[:, None]
        midx = np.minimum((u > cum).sum(1), q.shape[1] - 1)
        s_new = chain.nxt[s, midx]
        s_new = np.where(alive, s_new, s)
        Vp, Vn = V[s], V[s_new]
        qv += np.where(alive, (Vn - Vp) ** 2, 0.0)
        # a transition into a safe absorbing state ends the episode; it is
        # not fed to the monitors (no evidence about the certificate)
        mon_active = alive & ~chain.done[s_new]
        for m in monitors:
            m.update(Vp, Vn, mon_active, (s, midx))
        newly_unsafe = alive & chain.unsafe[s_new]
        for m in monitors:
            premax_tau[m.name] = np.where(newly_unsafe, runmax[m.name], premax_tau[m.name])
            runmax[m.name] = np.where(mon_active, np.maximum(runmax[m.name], m.stat), runmax[m.name])
        tau = np.where(newly_unsafe & (tau < 0), t, tau)
        if c_level is not None:
            reach = alive & (Vn >= c_level) & (hit_c < 0)
            qv_at_c = np.where(reach, qv, qv_at_c)
            hit_c = np.where(reach, t, hit_c)
        for m in monitors:
            a = alarm[m.name]
            fire = alive & (m.stat >= thr) & (a < 0)
            alarm[m.name] = np.where(fire, t, a)
        s = s_new
        alive = alive & ~chain.absorbing[s]
        if record_paths:
            paths.append(s[:record_paths].copy())
    out = dict(tau=tau, kl=kl, qv=qv, qv_at_c=qv_at_c, hit_c=hit_c)
    for k, v in alarm.items():
        out["alarm_" + k] = v
        out["runmax_" + k] = runmax[k]
        out["premax_" + k] = premax_tau[k]
    if record_paths:
        out["_paths"] = np.array(paths)
    return out


def summarise(out, monitor_names):
    """Violation-before-alarm (VBA), silent violation, and alarm rates."""
    tau = out["tau"]
    viol = tau > 0
    res = {"viol_rate": viol.mean(), "kl_mean": out["kl"].mean()}
    for n in monitor_names:
        a = out["alarm_" + n]
        caught_before = (a > 0) & (a < tau) & viol
        vba = viol & ~caught_before                     # T >= tau or no alarm
        silent = viol & ((a < 0) | (a > tau))
        res[f"{n}|alarm"] = (a > 0).mean()
        res[f"{n}|vba"] = vba.mean()
        res[f"{n}|silent"] = silent.mean()
        res[f"{n}|pre_catch_given_viol"] = caught_before.sum() / max(viol.sum(), 1)
    return res


def sweep_alpha(out, monitor_names, alphas):
    """Re-threshold one simulation at several levels alpha (alarm iff the
    evidence process ever reaches log(1/alpha)). Returns rows of
    (monitor, alpha, alarm_rate, pre_catch_given_viol, vba)."""
    rows = []
    tau = out["tau"]; viol = tau > 0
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
