"""Vectorised e-monitors. Each monitor sees only the certificate values
V(x_{t-1}), V(x_t) of B parallel trajectories (model-free), except the
likelihood-ratio monitor, which also sees the transition taken (model-based).

All monitors expose:
  reset(B, V0)
  update(Vprev, Vnew, active, info) -> None
  stat  : (B,) log of the evidence process (log wealth)
and alarm when stat >= log(1/alpha) (SR/CUSUM detectors: log statistic >=
log(1/alpha), which controls the average run length instead).
"""
import numpy as np

LOG_EPS = -700.0


class Direct:
    """Cao et al. 'Direct' barrier monitor: M_t = V(x_t)/V(x_0)
    (product e-process with lambda_t = 1 / V(x_{t-1}))."""
    name = "Direct"

    def reset(self, B, V0):
        self.V0 = np.maximum(V0, 1e-300)
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        s = np.log(np.maximum(Vn, 1e-300) / self.V0)
        self.stat = np.where(active, s, self.stat)


class DAB:
    """Data-driven adaptive betting of Cao et al. (their Eq. 4):
    S_t = g S_{t-1} + d_t, Q_t = g Q_{t-1} + d_t^2,
    lambda_t = min(max(S_t / (Q_t + eps), 0), U, 1 / V(x_t))."""
    name = "DAB"

    def __init__(self, gamma=0.92, U=100.0):
        self.g, self.U = gamma, U

    def reset(self, B, V0):
        self.S = np.zeros(B); self.Q = np.zeros(B); self.lam = np.zeros(B)
        self.stat = np.zeros(B)

    def stake_positive(self):
        return self.lam > 0

    def update(self, Vp, Vn, active, info=None):
        d = Vn - Vp
        f = np.maximum(1.0 + self.lam * d, 1e-300)
        self.stat = np.where(active, self.stat + np.log(f), self.stat)
        S = self.g * self.S + d
        Q = self.g * self.Q + d * d
        self.S = np.where(active, S, self.S)
        self.Q = np.where(active, Q, self.Q)
        lam = np.minimum(np.maximum(self.S / (self.Q + 1e-12), 0.0), self.U)
        lam = np.minimum(lam, 1.0 / np.maximum(Vn, 1e-12))
        self.lam = np.where(active, lam, self.lam)


class WindowBetting:
    """Simplified single-account version of the Giacobbe et al. log-return
    strategy (their Eq. 5). Scores W_i = D_i / B with B a known loss bound.
    U-L: uniform weights over the last m scores; T-L: exponential temporal
    weights with scale r over the whole history. The stake maximises the
    weighted historical log return over a grid of lambda in [0, lam_max]."""

    def __init__(self, B_loss, m=100, lam_max=0.75, temporal_scale=None, n_grid=31):
        self.Bl, self.m, self.lmax = B_loss, m, lam_max
        self.r = temporal_scale
        self.grid = np.linspace(0, lam_max, n_grid)
        self.name = "T-L" if temporal_scale else "U-L"

    def reset(self, B, V0):
        self.buf = np.zeros((B, self.m))
        self.obj = np.zeros((B, len(self.grid)))
        self.lam = np.zeros(B); self.stat = np.zeros(B)

    def stake_positive(self):
        return self.lam > 0

    def update(self, Vp, Vn, active, info=None):
        W = np.clip((Vn - Vp) / self.Bl, -1.0, None)
        f = np.maximum(1.0 + self.lam * W, 1e-300)
        self.stat = np.where(active, self.stat + np.log(f), self.stat)
        new = np.log1p(self.grid[None] * W[:, None])
        if self.r is None:
            old = np.log1p(self.grid[None] * self.buf[:, :1])
            obj = self.obj + new - old
            buf = np.concatenate([self.buf[:, 1:], W[:, None]], 1)
            self.buf = np.where(active[:, None], buf, self.buf)
        else:
            obj = np.exp(-1.0 / self.r) * self.obj + new
        self.obj = np.where(active[:, None], obj, self.obj)
        best = self.grid[np.argmax(self.obj, 1)]
        self.lam = np.where(active, best, self.lam)


class FixedLambda:
    """Product e-process prod (1 + lambda D_s) with constant lambda (Theorem 3).
    Requires a known one-step decrease bound kappa_minus (lambda <= 1/(2 k-))."""

    def __init__(self, lam, kappa_minus):
        self.lam = min(lam, 0.5 / kappa_minus)
        self.km = kappa_minus
        self.name = f"Fixed(l={self.lam:.3g})"

    def reset(self, B, V0):
        self.stat = np.zeros(B)
        self.qv = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        d = Vn - Vp
        f = np.maximum(1.0 + self.lam * d, 1e-300)
        self.stat = np.where(active, self.stat + np.log(f), self.stat)
        self.qv = np.where(active, self.qv + d * d, self.qv)


class GridMixture:
    """Certificate-calibrated mixture e-monitor (proposed, model-free).

    Uniform mixture of fixed, non-adaptive betting rules, all calibrated by the
    certificate only:
      absolute bets  lambda_j = (1/kappa_-) 2^{-j},       j = 0..n_abs-1
      relative bets  lambda_s = rho / V(x_{s-1}),         rho in rel_grid
    (rho = 1 is the Direct monitor). None of the stakes depends on past
    increments, so a monitor-aware attacker cannot steer them ('bet
    starvation' is impossible). Every component is a test supermartingale
    under the certificate null, hence so is the mixture (Ville at level alpha).
    Pathwise: log M_t >= max_j [l_j (V_t - V_0) - l_j^2 QV_t]   (l_j <= 1/(2k-))
              and log M_t >= rho log(V_t / V_0), minus log|G|  (Prop. 2)."""

    def __init__(self, kappa_minus, n_abs=5, rel_grid=(1.0, 0.5, 0.25), n_grid=None):
        if n_grid is not None:              # ablation helper: total size
            n_rel = min(len(rel_grid), max(0, n_grid - n_abs)) if n_grid > n_abs else 0
            n_abs = n_grid - n_rel
            rel_grid = tuple(rel_grid[:n_rel])
        self.lams = (1.0 / kappa_minus) / 2.0 ** np.arange(n_abs)
        self.rhos = np.array(rel_grid, float)
        self.G = len(self.lams) + len(self.rhos)
        self.name = f"CC-Mix-{self.G}" if n_grid is None else f"CC-Mix-{self.G}"

    def reset(self, B, V0):
        self.logw = np.zeros((B, self.G))
        self.stat = np.zeros(B)
        self.qv = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        d = (Vn - Vp)[:, None]
        la = self.lams[None]
        lr = self.rhos[None] / np.maximum(Vp, 1e-12)[:, None]
        lam = np.concatenate([la.repeat(len(Vp), 0), lr], 1)
        f = np.maximum(1.0 + lam * d, 1e-300)
        self.logw = np.where(active[:, None], self.logw + np.log(f), self.logw)
        mx = self.logw.max(1)
        s = mx + np.log(np.mean(np.exp(self.logw - mx[:, None]), 1))
        self.stat = np.where(active, s, self.stat)
        self.qv = np.where(active, self.qv + (d[:, 0]) ** 2, self.qv)


class LRMixture:
    """Model-based likelihood-ratio mixture over K known attack kernels
    (Theorem 2). info must carry (s_prev, m_idx): the transition taken."""

    def __init__(self, nominal_prob, attack_probs, name="LR-mix"):
        self.p = nominal_prob
        self.qs = attack_probs
        self.name = f"{name}(K={len(attack_probs)})"

    def reset(self, B, V0):
        self.logL = np.zeros((B, len(self.qs)))
        self.stat = np.zeros(B)

    def update(self, Vp, Vn, active, info=None):
        s, m = info
        p = self.p[s, m]
        for k, q in enumerate(self.qs):
            r = np.log(np.maximum(q[s, m], 1e-300)) - np.log(np.maximum(p, 1e-300))
            self.logL[:, k] = np.where(active, self.logL[:, k] + r, self.logL[:, k])
        mx = self.logL.max(1)
        s_ = mx + np.log(np.mean(np.exp(self.logL - mx[:, None]), 1))
        self.stat = np.where(active, s_, self.stat)


class SRDetector:
    """Shiryaev-Roberts / CUSUM e-detector (Shin et al.) over a lambda grid:
    R_t = (1 + R_{t-1})(1 + l D_t) (SR) or C_t = max(C_{t-1}, 1)(1 + l D_t)."""

    def __init__(self, kappa_minus, n_grid=8, ratio=2.0, kind="SR", n_cal=1):
        # n_cal: horizon calibration. R_t + (n - t) is a non-negative
        # supermartingale on t <= n, so alarming at R_t >= n_cal/alpha gives
        # P(false alarm within n_cal steps) <= alpha (Theorem 5a).
        self.ncal = n_cal
        lmax = 1.0 / kappa_minus
        self.lams = lmax / ratio ** np.arange(n_grid)
        self.kind = kind
        self.name = f"e-{kind}"

    def reset(self, B, V0):
        self.R = np.zeros((B, len(self.lams)))
        self.stat = np.full(B, LOG_EPS)

    def update(self, Vp, Vn, active, info=None):
        d = (Vn - Vp)[:, None]
        f = np.maximum(1.0 + self.lams[None] * d, 0.0)
        if self.kind == "SR":
            R = (1.0 + self.R) * f
        else:
            R = np.maximum(self.R, 1.0) * f
        self.R = np.where(active[:, None], R, self.R)
        s = np.log(np.maximum(self.R.mean(1), 1e-300)) - np.log(self.ncal)
        self.stat = np.where(active, s, self.stat)
