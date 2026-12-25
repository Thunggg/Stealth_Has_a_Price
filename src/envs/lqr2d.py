"""B2 continuous-control environment: 2D Stochastic LQR + pure-NumPy Neural Cert."""

from __future__ import annotations

import math
from typing import List, Optional, Tuple

import numpy as np


class LQR2DEnv:
    """2D closed-loop stochastic LQR system with unbounded Gaussian noise.

        x_{t+1} = A_cl x_t + w_t + u_atk,    w_t ~ N(0, sigma^2 I_2)
    Unsafe set: U = {x : ||x||_2 >= R_U}.
    """

    def __init__(
        self,
        A_cl: Optional[np.ndarray] = None,
        sigma: float = 0.07,
        R_U: float = 1.60,
        name: str = "lqr2d",
    ):
        self.A_cl = (
            np.array([[0.94, 0.04], [-0.02, 0.94]], dtype=np.float64)
            if A_cl is None
            else np.array(A_cl, dtype=np.float64)
        )
        self.sigma = float(sigma)
        self.R_U = float(R_U)
        self.name = name

    def sample_initial(self, rng: np.random.Generator, batch_size: int, std: float = 0.15) -> np.ndarray:
        return rng.normal(0.0, std, size=(batch_size, 2)).astype(np.float64)

    def step_batch(
        self,
        x: np.ndarray,
        rng: np.random.Generator,
        u_atk: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        nxt = x @ self.A_cl.T + rng.normal(0.0, self.sigma, size=x.shape)
        if u_atk is not None:
            nxt = nxt + u_atk
        return nxt

    def is_unsafe(self, x: np.ndarray) -> np.ndarray:
        return np.linalg.norm(x, axis=-1) >= self.R_U

    def safety_margin(self, x: np.ndarray) -> np.ndarray:
        return self.R_U - np.linalg.norm(x, axis=-1)

    @staticmethod
    def radial_attack(x: np.ndarray, magnitude: float) -> np.ndarray:
        norms = np.linalg.norm(x, axis=1, keepdims=True)
        direction = np.where(
            norms > 1e-6,
            x / np.maximum(norms, 1e-6),
            np.array([[1.0, 0.0]], dtype=np.float64),
        )
        return float(magnitude) * direction

    @staticmethod
    def log_gauss_density(x_next: np.ndarray, mean: np.ndarray, sigma: float) -> np.ndarray:
        diff = x_next - mean
        sq = np.sum(diff * diff, axis=-1)
        return -0.5 * sq / (sigma * sigma) - math.log(2.0 * math.pi * sigma * sigma)

    def tempered_t2_step_terms(
        self,
        x_t: np.ndarray,
        x_next: np.ndarray,
        A_hat: np.ndarray,
        atk_biases: np.ndarray,
        eps_err: float,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Compute per-step log likelihood ratios (B, K) and misspecification slack (B, K).

        Under A_hat = (1 - eps_err) * A_cl, the worst-case Gaussian log-LR drift bias
        for bias attack b_k satisfies kappa_{k,t} = ||b_k|| * eps_err * ||A_cl x_t|| / sigma^2.
        """
        mean_hat = x_t @ A_hat.T
        lp_nom = self.log_gauss_density(x_next, mean_hat, self.sigma)
        K = atk_biases.shape[0]
        B = x_t.shape[0]
        log_lrs_step = np.empty((B, K), dtype=np.float64)
        for k in range(K):
            lp_q = self.log_gauss_density(x_next, mean_hat + atk_biases[k], self.sigma)
            log_lrs_step[:, k] = lp_q - lp_nom

        if eps_err > 0.0:
            ax_norm = np.linalg.norm(x_t @ self.A_cl.T, axis=1, keepdims=True)
            b_norms = np.linalg.norm(atk_biases, axis=1, keepdims=True).T
            kappa_step = (eps_err * ax_norm * b_norms) / (self.sigma * self.sigma)
        else:
            kappa_step = np.zeros((B, K), dtype=np.float64)
        return log_lrs_step, kappa_step


class SimpleNeuralCert:
    """Pure-NumPy 2-layer tanh MLP with softplus output (V_theta(x) > 0).

    Used for fast CPU verification of B2 (zero PyTorch dependency).
    """

    def __init__(self, rng: np.random.Generator, hidden: int = 32):
        self.hidden = int(hidden)
        self.W1 = rng.normal(0.0, 0.5, size=(2, self.hidden))
        self.b1 = np.zeros(self.hidden, dtype=np.float64)
        self.W2 = rng.normal(0.0, 0.3, size=(self.hidden, self.hidden))
        self.b2 = np.zeros(self.hidden, dtype=np.float64)
        self.W3 = rng.normal(0.0, 0.3, size=(self.hidden, 1))
        self.b3 = np.array([-0.5], dtype=np.float64)

    def forward(self, x: np.ndarray):
        x = np.asarray(x, dtype=np.float64)
        z1 = x @ self.W1 + self.b1
        a1 = np.tanh(z1)
        z2 = a1 @ self.W2 + self.b2
        a2 = np.tanh(z2)
        z3 = (a2 @ self.W3 + self.b3).squeeze(-1)
        v = np.where(z3 > 20.0, z3, np.log1p(np.exp(np.clip(z3, -30.0, 20.0))))
        sig3 = 1.0 / (1.0 + np.exp(-np.clip(z3, -30.0, 30.0)))
        return v, (x, a1, a2, sig3)

    def value(self, x: np.ndarray) -> np.ndarray:
        return self.forward(x)[0]

    def grad_x(self, x: np.ndarray) -> np.ndarray:
        _, (_, a1, a2, sig3) = self.forward(x)
        dz3 = sig3[:, None]
        da2 = dz3 @ self.W3.T
        dz2 = da2 * (1.0 - a2 * a2)
        da1 = dz2 @ self.W2.T
        dz1 = da1 * (1.0 - a1 * a1)
        return dz1 @ self.W1.T

    def backward_params(self, dv: np.ndarray, cache) -> List[np.ndarray]:
        x, a1, a2, sig3 = cache
        dz3 = (dv * sig3)[:, None]
        gW3 = a2.T @ dz3
        gb3 = dz3.sum(axis=0)
        da2 = dz3 @ self.W3.T
        dz2 = da2 * (1.0 - a2 * a2)
        gW2 = a1.T @ dz2
        gb2 = dz2.sum(axis=0)
        da1 = dz2 @ self.W2.T
        dz1 = da1 * (1.0 - a1 * a1)
        gW1 = x.T @ dz1
        gb1 = dz1.sum(axis=0)
        return [gW1, gb1, gW2, gb2, gW3, gb3]

    def params(self) -> List[np.ndarray]:
        return [self.W1, self.b1, self.W2, self.b2, self.W3, self.b3]

    def local_delta_bound(self, x: np.ndarray, env: LQR2DEnv, min_floor: float = 0.015) -> np.ndarray:
        """Predictable 3-sigma Lipschitz increment bound for Additive T3 comparison."""
        g_norm = np.linalg.norm(self.grad_x(x), axis=-1)
        drift_norm = np.linalg.norm(x @ env.A_cl.T - x, axis=-1)
        return np.maximum(min_floor, 1.15 * g_norm * (drift_norm + 3.0 * env.sigma))

    def fit(
        self,
        env: LQR2DEnv,
        rng: np.random.Generator,
        steps: int = 420,
        mc_samples: int = 8,
        lr: float = 0.012,
    ) -> "SimpleNeuralCert":
        """Train supermartingale certificate with Adam (boundary + init + drift losses)."""
        m_adam = [np.zeros_like(p) for p in self.params()]
        v_adam = [np.zeros_like(p) for p in self.params()]
        b1, b2, eps_a = 0.9, 0.999, 1e-8

        for step_i in range(1, steps + 1):
            ang = rng.uniform(0.0, 2.0 * math.pi, size=128)
            rad = env.R_U * np.sqrt(rng.uniform(0.0, 1.0, size=128))
            x_safe = np.stack([rad * np.cos(ang), rad * np.sin(ang)], axis=1)

            ang_u = rng.uniform(0.0, 2.0 * math.pi, size=64)
            rad_u = rng.uniform(env.R_U, env.R_U + 0.5, size=64)
            x_unsafe = np.stack([rad_u * np.cos(ang_u), rad_u * np.sin(ang_u)], axis=1)

            x_init = rng.normal(0.0, 0.1, size=(32, 2))

            vu, cu = self.forward(x_unsafe)
            g_u = self.backward_params(-2.0 * np.maximum(0.0, 1.05 - vu) / len(vu) * 4.0, cu)

            vi, ci = self.forward(x_init)
            g_i = self.backward_params(2.0 * vi / len(vi) * 1.5, ci)

            vs, cs = self.forward(x_safe)
            x_nxt = env.step_batch(np.repeat(x_safe, mc_samples, axis=0), rng)
            vn_all, cn = self.forward(x_nxt)
            ev_nxt = vn_all.reshape(len(x_safe), mc_samples).mean(axis=1)
            viol = np.maximum(0.0, (ev_nxt - vs) + 0.003)
            d_ev = (2.0 * viol / len(x_safe)) * 15.0
            g_s_cur = self.backward_params(-d_ev, cs)
            g_s_nxt = self.backward_params(np.repeat(d_ev / mc_samples, mc_samples), cn)

            grads = [sum(gs) for gs in zip(g_u, g_i, g_s_cur, g_s_nxt)]
            for idx, (p, g) in enumerate(zip(self.params(), grads)):
                m_adam[idx] = b1 * m_adam[idx] + (1.0 - b1) * g
                v_adam[idx] = b2 * v_adam[idx] + (1.0 - b2) * (g * g)
                m_hat = m_adam[idx] / (1.0 - b1 ** step_i)
                v_hat = v_adam[idx] / (1.0 - b2 ** step_i)
                p -= lr * m_hat / (np.sqrt(v_hat) + eps_a)
        return self

    def save_npz(self, path: str) -> None:
        np.savez(path, W1=self.W1, b1=self.b1, W2=self.W2, b2=self.b2, W3=self.W3, b3=self.b3)

    @classmethod
    def load_npz(cls, path: str) -> "SimpleNeuralCert":
        data = np.load(path)
        obj = cls(np.random.default_rng(0), hidden=int(data["W1"].shape[1]))
        obj.W1 = data["W1"].astype(np.float64)
        obj.b1 = data["b1"].astype(np.float64)
        obj.W2 = data["W2"].astype(np.float64)
        obj.b2 = data["b2"].astype(np.float64)
        obj.W3 = data["W3"].astype(np.float64)
        obj.b3 = data["b3"].astype(np.float64)
        return obj
