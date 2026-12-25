"""Matplotlib previews of the data figures (the paper itself uses PGFPlots
on the exported CSVs). Synthetic inputs give plots titled with the
synthetic label and file names prefixed SYNTHETIC_."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..utils.io import SYNTHETIC_LABEL


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _load(d: Path, name: str):
    for pre in ("", "SYNTHETIC_"):
        p = d / f"{pre}{name}"
        if p.exists():
            return pd.read_csv(p), pre == "SYNTHETIC_"
    return None, False


def previews(run_dir: str | Path, out_dir: str | Path | None = None) -> list[Path]:
    plt = _plt()
    d = Path(run_dir)
    od = Path(out_dir) if out_dir else d
    od.mkdir(parents=True, exist_ok=True)
    out = []

    def save(fig, name, syn):
        if syn:
            fig.suptitle(SYNTHETIC_LABEL, color="red", fontsize=9)
        p = od / ("SYNTHETIC_" + name if syn else name)
        fig.savefig(p, dpi=110, bbox_inches="tight")
        plt.close(fig)
        out.append(p)

    df, syn = _load(d, "rq1_kl_vs_violation.csv")
    if df is not None:
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        for (e, c), g in df.groupby(["env", "cert"]):
            ax.scatter(g.QA, g.KL, s=12, label=f"{e}/{c}")
            g2 = g.sort_values("QA")
            ax.plot(g2.QA, g2.bound_V, lw=0.8)
        ax.set_xlabel("violation probability Q(A)")
        ax.set_ylabel("path KL (nats)")
        ax.legend(fontsize=6)
        save(fig, "preview_rq1.png", syn)
    df, syn = _load(d, "rq2_vba_vs_alpha.csv")
    if df is not None:
        g = df[df.attack == "h-transform"].copy()
        g["eps_alpha"] = g.V0 / g.alpha
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        for (e, c, m), s in g.groupby(["env", "cert", "monitor"]):
            s = s.groupby("eps_alpha").pre_catch_given_viol.mean()
            ax.plot(s.index, s.values, marker=".", lw=0.8, label=f"{e}/{c}/{m}")
        ax.set_xscale("log")
        ax.set_xlabel("eps / alpha")
        ax.set_ylabel("pre-violation catch | violation")
        ax.legend(fontsize=4, ncol=2)
        save(fig, "preview_rq2.png", syn)
    df, syn = _load(d, "rq2b_qv_vs_catch.csv")
    if df is not None and len(df):
        fig, ax = plt.subplots(figsize=(4.5, 3.2))
        for c, s in df.groupby("caught"):
            ax.scatter(s.qv, s.kl, s=4, label="caught" if c else "missed")
        ax.axvline(df.theta.iloc[0], ls="--", c="k", lw=0.8)
        ax.set_xscale("log")
        ax.set_xlabel("QV at sigma_c")
        ax.set_ylabel("path KL")
        ax.legend(fontsize=6)
        save(fig, "preview_rq2b.png", syn)
    return out
