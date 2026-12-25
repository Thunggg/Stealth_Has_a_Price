"""Shared builders for the experiment drivers."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from ..baselines import DAB, Direct, WindowBetting
from ..envs.chains import Chain, make_env
from ..methods.certificates import (
    check_supermartingale,
    cosh_barrier,
    decrease_bound,
    dilated_certificate,
    hitting_probability,
)
from ..methods.monitors import CCMix, LRMix
from ..utils.io import SYNTHETIC_LABEL, write_csv
from ..utils.logging import get_logger

LOG = get_logger("stealth_emonitor.experiments")
CERT_TOL = 1e-9


@dataclass
class Built:
    chain: Chain
    certs: dict[str, np.ndarray]
    cfg: dict[str, Any]


def build(env_cfg: dict[str, Any]) -> Built:
    """Chain + certificates of one benchmark; every certificate is checked
    against Def. 4.1 at tolerance CERT_TOL before use."""
    ch = make_env(env_cfg)
    h = hitting_probability(ch)
    certs = {"h": h}
    if env_cfg.get("dilated"):
        certs["Vdelta"] = dilated_certificate(ch, int(env_cfg["dilated"]))
    if env_cfg["env"] == "lqr1d":
        kw = env_cfg["kw"]
        certs["cosh"] = cosh_barrier(ch, kw["sigma"], kw["stop_rate"], unsafe_at=kw.get("unsafe_at", 3.0))
    for k, V in certs.items():
        viol = check_supermartingale(ch, V)
        if viol >= CERT_TOL:
            raise AssertionError(f"certificate {k} fails Def. 4.1 (max PV - V = {viol:g})")
    return Built(ch, certs, env_cfg)


def monitors_for(ch: Chain, V: np.ndarray, attack_kernels=None, mcfg: dict | None = None):
    """The monitor set of Table 2: Direct, DAB, U-L, T-L, CC-Mix(-8), LR-Mix."""
    mcfg = mcfg or {}
    km = decrease_bound(ch, V)
    bl = max(km, 1e-3)
    dab = mcfg.get("dab", {})
    win = mcfg.get("window", {})
    cc = mcfg.get("ccmix", {})
    mons = [Direct(), DAB(gamma=dab.get("gamma", 0.92), U=dab.get("U", 100.0)),
            WindowBetting(bl, m=win.get("m", 100), lam_max=win.get("lam_max", 0.75),
                          n_grid=win.get("n_grid", 31)),
            WindowBetting(bl, lam_max=win.get("lam_max", 0.75), n_grid=win.get("n_grid", 31),
                          temporal_scale=win.get("temporal_scale", 50.0)),
            CCMix(km, n_abs=cc.get("n_abs", 5), rel_grid=tuple(cc.get("rel_grid", (1.0, 0.5, 0.25))))]
    if attack_kernels:
        mons.append(LRMix(ch.prob, attack_kernels))
    return mons, km


class Writer:
    """Collects written files; labels synthetic outputs in the file name."""

    def __init__(self, out_dir: Path, synthetic: bool) -> None:
        self.dir, self.synthetic = Path(out_dir), synthetic
        self.files: list[str] = []
        self.env_steps = 0

    def csv(self, df: pd.DataFrame, name: str) -> Path:
        if self.synthetic:
            df = df.copy()
            df.insert(0, "synthetic_label", SYNTHETIC_LABEL)
        p = write_csv(df, self.dir / name, self.synthetic)
        self.files.append(str(p.relative_to(self.dir)))
        return p


def kl2(q, p):
    q = np.clip(q, 1e-15, 1 - 1e-15)
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return q * np.log(q / p) + (1 - q) * np.log((1 - q) / (1 - p))


RunFn = Callable[[dict, Writer], None]
