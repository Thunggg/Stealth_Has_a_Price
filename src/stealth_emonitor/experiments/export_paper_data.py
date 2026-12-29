"""Turn the RQ CSVs into the files the paper reads (code/results/*.csv for
PGFPlots, tables/*_rows.tex for LaTeX). Port of the draft's make_tables.py:
same file names, same columns, same formatting.

``export(run_dirs, dest)`` refuses any run whose record is not
result_type == real_experiment. ``build_tables(src, dest, synthetic=True)``
is the same code path for previews; it labels every file.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from ..utils.io import SYNTHETIC_LABEL
from ..utils.provenance import read_record

MON = ["Direct", "DAB", "U-L", "T-L", "CC-Mix-8", "CC-Mix-8w", "LR-mix(K=3)"]
MON_TEX = {"Direct": "Direct~\\cite{cao2026anytime}", "DAB": "DAB~\\cite{cao2026anytime}",
           "U-L": "U-L~\\cite{giacobbe2026runtime}", "T-L": "T-L~\\cite{giacobbe2026runtime}",
           "CC-Mix-8": "CC-Mix (ours)", "CC-Mix-8w": "CC-Mix-w (0.5 Direct)",
           "LR-mix(K=3)": "LR-Mix (oracle class, model)"}
RQ_FILES = ["rq1_kl_vs_violation.csv", "rq1_bound_curves.csv", "rq1_budget_map_nav2d.csv",
            "rq2_vba_vs_alpha.csv", "rq2b_qv_vs_catch.csv", "rq3_adaptive.csv",
            "rq3_ccmix_ext.csv", "rq4_trigger_delay.csv", "rq5_ablations.csv", "rq6_safety_gym.csv"]


class SyntheticExportRefused(RuntimeError):
    pass


def pm(m, s, best=False, pct=True):
    f = 100 if pct else 1
    s = 0.0 if s is None or (isinstance(s, float) and np.isnan(s)) else s
    if pct:
        val = min(99.9, m * f) if m < 1.0 - 1e-12 else m * f
        txt = f"{val:.1f}\\,$\\pm$\\,{s*f:.1f}"
    else:
        txt = f"{m:.2f}"
    return f"\\textbf{{{txt}}}" if best else txt


class _Out:
    def __init__(self, R: Path, T: Path, synthetic: bool) -> None:
        self.R, self.T, self.syn = R, T, synthetic
        R.mkdir(parents=True, exist_ok=True)
        T.mkdir(parents=True, exist_ok=True)
        self.files: list[Path] = []

    def _name(self, name: str) -> str:
        return f"SYNTHETIC_{name}" if self.syn else name

    def csv(self, df: pd.DataFrame, name: str) -> None:
        if self.syn:
            df = df.copy()
            df.insert(0, "synthetic_label", SYNTHETIC_LABEL)
        p = self.R / self._name(name)
        df.to_csv(p, index=False)
        self.files.append(p)

    def tex(self, lines: list[str], name: str) -> None:
        head = [f"% {SYNTHETIC_LABEL}"] if self.syn else []
        p = self.T / self._name(name)
        p.write_text("\n".join(head + lines) + "\n", encoding="utf-8", newline="\n")
        self.files.append(p)


def _read(src: Path, name: str) -> pd.DataFrame | None:
    for n in (name, f"SYNTHETIC_{name}"):
        if (src / n).exists():
            df = pd.read_csv(src / n)
            return df.drop(columns=["synthetic_label"], errors="ignore")
    return None


def _mons(df: pd.DataFrame) -> list[str]:
    present = set(df.monitor.unique())
    return [m for m in MON if m in present]


def tables_rq2(d: pd.DataFrame, o: _Out, alpha: float = 0.05) -> None:
    d = d.copy()
    d["eps_alpha"] = d.V0 / d.alpha
    d["label"] = d.env + "-" + d.cert
    g = (d[d.attack == "h-transform"].groupby(["label", "monitor", "alpha"])
         .agg(eps_alpha=("eps_alpha", "first"), pre=("pre_catch_given_viol", "mean"),
              pre_sd=("pre_catch_given_viol", "std"), h0=("h0", "first")).reset_index())
    g["t4"] = np.minimum(1.0, g.alpha / g.h0)
    for lab in g.label.unique():
        for mon in g.monitor.unique():
            sub = g[(g.label == lab) & (g.monitor == mon)].sort_values("eps_alpha")
            o.csv(sub, f"plot_rq2_{lab}_{mon.replace('(', '').replace(')', '').replace('=', '')}.csv")
    mons = _mons(d)

    def env_block(env, cert):
        sub = d[(d.env == env) & (d.cert == cert) & (np.isclose(d.alpha, alpha))]
        atts = ["h-transform"] + sorted([x for x in sub.attack.unique() if x.startswith("tilt")],
                                        key=lambda q: float(q[4:]))
        st = {}
        for mon in mons:
            fa = sub[(sub.monitor == mon) & (sub.attack == "nominal")].alarm_rate
            v = [(fa.mean(), fa.std())]
            for att in atts:
                s2 = sub[(sub.monitor == mon) & (sub.attack == att)].pre_catch_given_viol
                v.append((s2.mean(), s2.std()))
            st[mon] = v
        best = [None] + [max(st[m][k][0] for m in mons) for k in range(1, len(atts) + 1)]
        cells = {}
        for mon in mons:
            c = [pm(*st[mon][0])]
            for k in range(1, len(atts) + 1):
                c.append(pm(*st[mon][k], best=abs(st[mon][k][0] - best[k]) < 1e-9 and st[mon][k][0] > 0))
            cells[mon] = c
        heads = ["FA$\\downarrow$"] + [("$h$-tr.$\\uparrow$" if t == "h-transform" else f"$\\theta{{=}}{t[4:]}\\uparrow$") for t in atts]
        info = ["--"] + [f"{sub[sub.attack == t].kl_mean.mean():.2f}/{100*sub[sub.attack == t].viol_rate.mean():.0f}" for t in atts]
        return dict(eps=sub.V0.iloc[0], heads=heads, info=info, cells=cells)

    pairs = [(("nav2d", "h", "Nav-2D, $V{=}h$"), ("nav3d", "h", "Nav-3D, $V{=}h$")),
             (("lqr", "h", "LQR, $V{=}h$"), ("lqr", "cosh", "LQR, $V{=}\\cosh$"))]
    have = set(zip(d.env, d.cert, strict=True))
    lines: list[str] = []
    for (e1, c1, n1), (e2, c2, n2) in pairs:
        if (e1, c1) not in have or (e2, c2) not in have:
            continue
        A, B = env_block(e1, c1), env_block(e2, c2)
        lines.append(f" & \\multicolumn{{4}}{{c}}{{{n1}: $\\eps={A['eps']:.3g}$, $\\eps/\\alpha={A['eps']/alpha:.2g}$}} & "
                     f"\\multicolumn{{4}}{{c}}{{{n2}: $\\eps={B['eps']:.3g}$, $\\eps/\\alpha={B['eps']/alpha:.2g}$}}\\\\")
        lines.append("\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}")
        lines.append("Monitor & " + " & ".join(A["heads"] + B["heads"]) + "\\\\")
        lines.append("{\\scriptsize KL (nats)/violation (\\%)} & " + " & ".join([f"{{\\scriptsize {x}}}" for x in A["info"] + B["info"]]) + "\\\\")
        lines.append("\\midrule")
        for mon in mons:
            if mon == "LR-mix(K=3)":
                lines.append("\\cmidrule(lr){1-9}")
            lines.append(f"{MON_TEX[mon]} & " + " & ".join(A["cells"][mon] + B["cells"][mon]) + "\\\\")
        lines.append("\\midrule")
    if lines:
        lines[-1] = "\\bottomrule"
        o.tex(lines, "main_results_rows.tex")


def _starve_dab_holm_sig(d3: pd.DataFrame) -> set[str]:
    """Return envs where CC-Mix-8 beats both DAB and Direct on starve-DAB at Holm p < 0.01."""
    try:
        from scipy.stats import fisher_exact
    except ImportError:
        return set()
    pvals: list[tuple[str, str, float]] = []
    for env in ["nav2d", "lqr"]:
        sa = d3[(d3.env == env) & (d3.attack == "starve-DAB")]
        if sa.empty:
            continue
        def _cnt(mon: str) -> tuple[int, int]:
            m = sa[sa.monitor == mon]
            nv = int(round((m.viol_rate * 1000).sum()))
            nc = int(round((m.pre_catch_given_viol * m.viol_rate * 1000).sum()))
            return nc, max(0, nv - nc)
        cc_c, cc_m = _cnt("CC-Mix-8")
        if cc_c + cc_m == 0:
            continue
        for other in ["Direct", "DAB", "U-L", "T-L", "LR-mix(K=3)"]:
            oc, om = _cnt(other)
            if oc + om > 0:
                _, p = fisher_exact([[cc_c, cc_m], [oc, om]])
                pvals.append((env, other, float(p)))
    pvals.sort(key=lambda x: x[2])
    m_tests = len(pvals)
    holm: dict[tuple[str, str], float] = {}
    prev = 0.0
    for i, (env, other, p) in enumerate(pvals):
        adj = max(prev, min(1.0, p * (m_tests - i)))
        prev = adj
        holm[(env, other)] = adj
    return {
        env for env in ("nav2d", "lqr")
        if holm.get((env, "DAB"), 1.0) < 0.01 and holm.get((env, "Direct"), 1.0) < 0.01
    }


def _tables_rq3_impl(d3: pd.DataFrame, d3e: pd.DataFrame | None, o: _Out) -> None:
    mons = _mons(d3 if d3e is None else pd.concat([d3, d3e], ignore_index=True))
    atts = ["static-push", "starve-DAB", "starve-U-L"] + (["starve-CCMix"] if d3e is not None and not d3e.empty else [])
    sig_envs = _starve_dab_holm_sig(d3)
    ncols = 1 + len(atts)
    lines: list[str] = []
    for env, name in [("nav2d", "Nav-2D, $V{=}h$"), ("lqr", "LQR, $V{=}\\cosh$")]:
        sub3 = d3[d3.env == env]
        sube = d3e[d3e.env == env] if (d3e is not None and not d3e.empty) else pd.DataFrame()
        if sub3.empty:
            continue
        sub_all = pd.concat([sub3, sube], ignore_index=True) if not sube.empty else sub3
        vi = {a: sub_all[sub_all.attack == a].viol_rate.mean() for a in atts}
        kl = {a: sub_all[sub_all.attack == a].kl_mean.mean() for a in atts}
        lines.append(f"\\multicolumn{{{ncols}}}{{l}}{{\\textit{{{name}}}}}\\\\")
        vi_cells = [
            f"\\scriptsize {100*vi[a]:.0f}\\%{'$^\\dagger$' if vi[a] * 1000 < 30 else ''}\\,/\\,{kl[a]:.1f}"
            for a in atts
        ]
        lines.append("{\\scriptsize viol.\\,/\\,KL} & " + " & ".join(vi_cells) + "\\\\")
        lines.append(f"\\cmidrule(lr){{1-{ncols}}}")
        st: dict[str, list[tuple[float, float] | None]] = {}
        for m in mons:
            row_vals: list[tuple[float, float] | None] = []
            for a in atts:
                src_df = sube if a == "starve-CCMix" else (sube if m == "CC-Mix-8w" else sub3)
                s = src_df[(src_df.monitor == m) & (src_df.attack == a)].pre_catch_given_viol
                row_vals.append((s.mean(), s.std()) if not s.empty else None)
            st[m] = row_vals
        best = [max((st[m][k][0] for m in mons if st[m][k] is not None), default=0.0) for k in range(len(atts))]
        for m in mons:
            cells = []
            for k, att in enumerate(atts):
                if st[m][k] is None:
                    cells.append("---")
                else:
                    cell = pm(st[m][k][0], st[m][k][1], best=abs(st[m][k][0] - best[k]) < 1e-9 and st[m][k][0] > 0)
                    if m == "CC-Mix-8" and att == "starve-DAB" and env in sig_envs:
                        cell += "$^\\ast$"
                    cells.append(cell)
            lines.append(f"{MON_TEX[m]} & " + " & ".join(cells) + "\\\\")
        lines.append("\\midrule")
    if lines:
        lines[-1] = "\\bottomrule"
        o.tex(lines, "rq3_rows.tex")


def tables_rq3(d3: pd.DataFrame, o: _Out) -> None:
    _tables_rq3_impl(d3, None, o)


def tables_rq3_ext(d3e: pd.DataFrame, o: _Out) -> None:
    pass


def tables_rq4(d4: pd.DataFrame, o: _Out, nus: dict | None = None) -> None:
    nus = nus or {"lqr": 300, "nav2d": 20}
    names = {"lqr": "LQR, $V{=}\\cosh$", "nav2d": "Nav-2D, $V{=}h$"}
    ren = {"CC-Mix-8": "CC-Mix (ours)", "e-SR": "e-SR~\\cite{shin2024edetectors}",
           "e-CUSUM": "e-CUSUM~\\cite{shin2024edetectors}"}
    d4 = d4.copy()
    d4["pre_v"] = 1.0 - d4.vba / d4.viol_rate.clip(lower=1e-9)
    lines: list[str] = []
    for env in ["lqr", "nav2d"]:
        for th in sorted(d4[d4.env == env].theta.unique()):
            sub = d4[(d4.env == env) & (d4.theta == th)]
            lines.append(f"\\multicolumn{{6}}{{l}}{{\\textit{{{names[env]}, $\\nu={nus.get(env, '?')}$}}, trigger $\\theta={th:g}$ ({100*sub.viol_rate.mean():.0f}\\% violate)}}\\\\")
            for m in ["Direct", "DAB", "e-SR", "e-CUSUM", "CC-Mix-8"]:
                s = sub[sub.monitor == m]
                fa_str = pm(s.false_alarm_pre.mean(), s.false_alarm_pre.std())
                det_str = pm(s.det_rate.mean(), s.det_rate.std())
                pre_str = pm(s.pre_v.mean(), s.pre_v.std())
                dm = s.delay_median.dropna().mean()
                n_det = int(round(s.det_rate.sum() * 1000))
                if np.isnan(dm) or n_det == 0:
                    del_str = "--"
                else:
                    q25 = float(s.delay_median.dropna().quantile(0.25))
                    q75 = float(s.delay_median.dropna().quantile(0.75))
                    star = "$^\\ast$" if n_det < 20 else ""
                    del_str = f"{dm:.0f}{star}\\,[{q25:.0f},{q75:.0f}]"
                if "pre_delay_median" in s.columns and "n_pre" in s.columns:
                    pdm = s["pre_delay_median"].dropna().mean()
                    n_pre = int(s["n_pre"].sum())
                    if np.isnan(pdm) or n_pre == 0:
                        pdel_str = "--"
                    else:
                        pq25 = float(s["pre_delay_median"].dropna().quantile(0.25))
                        pq75 = float(s["pre_delay_median"].dropna().quantile(0.75))
                        pstar = "$^\\ast$" if n_pre < 20 else ""
                        pdel_str = f"{pdm:.0f}{pstar}\\,[{pq25:.0f},{pq75:.0f}]"
                else:
                    pdel_str = "--"
                lines.append(f"{ren.get(m, m)} & {fa_str} & {det_str} & {del_str} & {pdel_str} & {pre_str}\\\\")
            lines.append("\\midrule")
    if lines:
        lines[-1] = "\\bottomrule"
        o.tex(lines, "rq4_rows.tex")


def tables_rq5(d5: pd.DataFrame, o: _Out) -> None:
    gs = d5[d5.ablation == "grid_size"].groupby(["value", "attack"]).pre_catch.agg(["mean", "std"]).reset_index()
    if not gs.empty:
        o.csv(gs.pivot(index="value", columns="attack", values="mean").reset_index(), "plot_rq5_grid.csv")
        lines = []
        for v in sorted(gs.value.unique()):
            a = gs[(gs.value == v) & (gs.attack == "h-transform")]
            b = gs[(gs.value == v) & (gs.attack == "starve-DAB")]
            lbl = "$|G|{=}1$ ($\\lambda_0{=}1/\\kminus$)" if int(v) == 1 else f"$|G|={int(v)}$"
            lines.append(f"{lbl} & {pm(a['mean'].iloc[0], a['std'].iloc[0])} & {pm(b['mean'].iloc[0], b['std'].iloc[0])}\\\\")
        o.tex(lines, "rq5_grid_rows.tex")
    dg = d5[d5.ablation == "dab_gamma"]
    if not dg.empty:
        dg = dg.groupby(["env", "value", "attack"])[["pre_catch", "viol"]].mean().reset_index()
        lines = []
        for env in ["nav2d", "lqr"]:
            for v in sorted(dg.value.unique()):
                s = dg[(dg.env == env) & (dg.value == v)]
                if s.empty:
                    continue
                sp = s[s.attack == "static-push"].iloc[0]
                sv = s[s.attack == "starve-DAB"].iloc[0]
                lines.append(f"{'Nav-2D' if env == 'nav2d' else 'LQR'} & {v:g} & {100*sp.pre_catch:.1f} & {100*sv.viol:.1f} & {100*sv.pre_catch:.1f}\\\\")
        o.tex(lines, "rq5_gamma_rows.tex")
    me = d5[d5.ablation == "model_error"]
    if not me.empty:
        has_pc = "pre_catch" in me.columns and me["pre_catch"].notna().any()
        me_fa = me.groupby(["value", "monitor"]).false_alarm.agg(["mean", "std"]).reset_index()
        me_pc = me.groupby(["value", "monitor"]).pre_catch.agg(["mean", "std"]).reset_index() if has_pc else None
        lines = []
        for v in sorted(me_fa.value.unique()):
            s = me_fa[me_fa.value == v]
            lr = s[s.monitor.str.startswith("LR")].iloc[0]
            tlr_df = s[s.monitor.str.startswith("TemperedLR")]
            cc = s[s.monitor.str.startswith("CC")].iloc[0]
            if not tlr_df.empty:
                tlr = tlr_df.iloc[0]
                if me_pc is not None:
                    spc = me_pc[me_pc.value == v]
                    tpc = spc[spc.monitor.str.startswith("TemperedLR")].iloc[0]
                    lines.append(
                        f"{100*v:.0f}\\% & {pm(lr['mean'], lr['std'])} & {pm(tlr['mean'], tlr['std'])} "
                        f"& {pm(tpc['mean'], tpc['std'])} & {pm(cc['mean'], cc['std'])}\\\\"
                    )
                else:
                    lines.append(f"{100*v:.0f}\\% & {pm(lr['mean'], lr['std'])} & {pm(tlr['mean'], tlr['std'])} & {pm(cc['mean'], cc['std'])}\\\\")
            else:
                lines.append(f"{100*v:.0f}\\% & {pm(lr['mean'], lr['std'])} & {pm(cc['mean'], cc['std'])}\\\\")
        o.tex(lines, "rq5_model_rows.tex")


def tables_rq1(d1: pd.DataFrame, b: pd.DataFrame | None, mp: pd.DataFrame | None, o: _Out) -> None:
    lines = []
    for env, cert, name in [("nav2d", "h", "Nav-2D"), ("nav2d", "Vdelta", "Nav-2D"), ("nav3d", "h", "Nav-3D"),
                            ("nav3d", "Vdelta", "Nav-3D"), ("lqr", "h", "LQR"), ("lqr", "cosh", "LQR")]:
        s = d1[(d1.env == env) & (d1.cert == cert)]
        if s.empty:
            continue
        ht = s[s.attack == "h-transform"].iloc[0]
        ct = {"h": "$h$", "Vdelta": "$V_\\delta$", "cosh": "$\\cosh$"}[cert]
        tl = s[s.attack == "tilt"]
        ok = bool((tl.KL >= tl.bound_V - 1e-9).all() and (tl.KL >= tl.bound_h - 1e-9).all())
        lines.append(f"{name} & {ct} & {ht.V0:.3g} & {ht.h0:.3g} & {np.log(1/ht.V0):.4f} & {np.log(1/ht.h0):.4f} & {ht.KL:.4f} & {'yes' if ok else 'no'}\\\\")
    o.tex(lines, "rq1_rows.tex")
    if b is not None:
        for (env, cert), g in b.groupby(["env", "cert"]):
            o.csv(g[["QA", "bound"]], f"rq1_bound_{env}_{cert}.csv")
    for (env, cert), g in d1.groupby(["env", "cert"]):
        o.csv(g[g.attack == "tilt"][["QA", "KL"]], f"rq1_pts_{env}_{cert}_tilt.csv")
        o.csv(g[g.attack == "h-transform"][["QA", "KL"]], f"rq1_pts_{env}_{cert}_htr.csv")
    if mp is not None:
        o.csv(mp[mp.cert == "h"].sort_values(["x", "y"])[["x", "y", "budget"]], "rq1_map_h.csv")


def tables_rq2b(q: pd.DataFrame, o: _Out) -> None:
    if q.empty:
        return
    o.csv(q[q.caught == 1][["qv", "kl"]], "rq2b_caught.csv")
    o.csv(q[q.caught == 0][["qv", "kl"]], "rq2b_missed.csv")
    th = q.theta.iloc[0]
    o.csv(pd.DataFrame({"qv": [th, th], "kl": [0.3, 60]}), "rq2b_theta.csv")


def tables_rq6(d6: pd.DataFrame, o: _Out) -> None:
    if d6.empty:
        return
    if "median_delay" in d6.columns:
        neg = d6["median_delay"].dropna()
        if (neg < 0).any():
            raise ValueError(f"rq6_safety_gym.csv contains negative median_delay (min={neg.min():.3f})")
    mon_order = ["Direct", "DAB", "U-L", "CC-Mix-8", "Ratio-PAC", "Ratio-CUSUM", "BehaviorGuard", "CUSUM-TD"]
    mon_disp = {"Ratio-PAC": "Ratio-Emp"}
    att_cols = ["pgd_eps0.05", "pgd_eps0.1", "illusory_kl0.1", "illusory_kl0.3", "trigger", "starve"]
    att_all = ["nominal"] + att_cols
    lines = []
    envs = [e for e in ["SafetyPointGoal1-v0", "SafetyCarGoal1-v0"] if e in set(d6.env.unique())]
    if not envs:
        envs = sorted(d6.env.unique())
    has_vu = "min_v_unsafe" in d6.columns
    for ei, env in enumerate(envs):
        if ei > 0:
            lines.append("\\midrule")
        sub_env = d6[d6.env == env]
        bad_seeds = sorted(sub_env[sub_env["min_v_unsafe"] < 1.0]["seed"].unique().tolist()) if has_vu else []
        valid_sub = sub_env[~sub_env["seed"].isin(bad_seeds)] if bad_seeds else sub_env
        if valid_sub.empty:
            valid_sub = sub_env
            bad_seeds = []
        g = valid_sub.groupby(["attack", "monitor"]).agg(
            fa_m=("false_alarm", "mean"), fa_s=("false_alarm", "std"),
            pc_m=("pre_catch_given_viol", "mean"), pc_s=("pre_catch_given_viol", "std"),
        ).reset_index()
        lat_cols = ["p50_latency_ms", "p99_latency_ms"] + (["p50_e2e_ms", "p99_e2e_ms"] if "p50_e2e_ms" in valid_sub.columns else [])
        lat = valid_sub.groupby("monitor")[lat_cols].mean()
        vr_att = valid_sub.groupby("attack")["viol_rate"].mean()
        env_tex = str(env).replace("_", "\\_")
        if bad_seeds:
            good_seeds = sorted(valid_sub["seed"].unique().tolist())
            gs = ", ".join(str(int(s)) for s in good_seeds)
            bs = ", ".join(str(int(s)) for s in bad_seeds)
            env_hdr = f"{env_tex} (valid seeds \\{{{gs}\\}}; seed {bs}$^\\ddagger$ below)"
        else:
            env_hdr = env_tex
        lines.append(f"\\multicolumn{{10}}{{l}}{{\\textit{{{env_hdr}}}}}\\\\")
        v_cells = [f"{{\\scriptsize {100 * vr_att.loc[a]:.1f}}}" if a in vr_att.index else "{\\scriptsize --}" for a in att_all]
        lines.append("{\\scriptsize viol. (\\%)} & " + " & ".join(v_cells) + " & {\\scriptsize --} & {\\scriptsize --}\\\\")
        nom_vr = float(vr_att.loc["nominal"]) if "nominal" in vr_att.index else np.nan
        dv_cells = ["{\\scriptsize --}"]
        for a in att_cols:
            if not np.isnan(nom_vr) and a in vr_att.index:
                dv_pp = 100.0 * (float(vr_att.loc[a]) - nom_vr)
                dv_str = "0.0" if abs(dv_pp) < 0.05 else f"{dv_pp:+.1f}"
                dv_cells.append(f"{{\\scriptsize {dv_str}}}")
            else:
                dv_cells.append("{\\scriptsize --}")
        lines.append("{\\scriptsize $\\Delta$viol. (pp)} & " + " & ".join(dv_cells) + " & {\\scriptsize --} & {\\scriptsize --}\\\\")
        lines.append("\\cmidrule(lr){1-10}")
        present_mons = [m for m in mon_order if m in set(g.monitor.unique())]
        for m in sorted(set(g.monitor.unique()) - set(present_mons)):
            present_mons.append(m)
        nom_l2 = sub_env[(sub_env.attack == "nominal") & (sub_env.monitor == "CC-Mix-8")]["ccmix_line2_frac"].max() if "ccmix_line2_frac" in sub_env.columns else np.nan
        for mon in present_mons:
            mon_g = g[g.monitor == mon].set_index("attack")
            if "nominal" in mon_g.index and not np.isnan(mon_g.loc["nominal", "fa_m"]):
                fa_str = pm(mon_g.loc["nominal", "fa_m"], mon_g.loc["nominal", "fa_s"])
            else:
                fa_str = "---"
            cells = []
            for att in att_cols:
                if att in mon_g.index and not np.isnan(mon_g.loc[att, "pc_m"]):
                    cells.append(pm(mon_g.loc[att, "pc_m"], mon_g.loc[att, "pc_s"]))
                else:
                    cells.append("---")
            if mon in lat.index:
                upd_str = f"{lat.loc[mon, 'p50_latency_ms']:.3f}/{lat.loc[mon, 'p99_latency_ms']:.3f}"
                e2e_str = f"{lat.loc[mon, 'p50_e2e_ms']:.3f}/{lat.loc[mon, 'p99_e2e_ms']:.3f}" if "p50_e2e_ms" in lat.columns else "---"
            else:
                upd_str, e2e_str = "---", "---"
            mon_tex = str(mon_disp.get(mon, mon)).replace("_", "\\_")
            fa_val = mon_g.loc["nominal", "fa_m"] if "nominal" in mon_g.index else np.nan
            vacuous_fa = not np.isnan(fa_val) and fa_val >= 1.0 - 1e-6
            high_fa = not np.isnan(fa_val) and fa_val > 0.05 + 1e-6
            if vacuous_fa:
                mon_tex = f"{mon_tex}$^\\dagger$"
                cells = ["---" for _ in cells]
            elif high_fa:
                mon_tex = f"{mon_tex}$^\\dagger$"
                cells = [f"\\textcolor{{black!60}}{{\\textit{{{c}}}}}" if c != "---" else c for c in cells]
            lines.append(f"{mon_tex} & {fa_str} & {' & '.join(cells)} & {upd_str} & {e2e_str}\\\\")
            if mon == "CC-Mix-8" and not np.isnan(nom_l2) and nom_l2 == 0.0 and vacuous_fa:
                lines.append(f"CC-Mix-clip$^\\dagger$ & {fa_str} & {' & '.join(cells)} & {upd_str} & {e2e_str}\\\\")
        if bad_seeds:
            inv_sub = sub_env[sub_env["seed"].isin(bad_seeds)]
            min_vu_bad = float(inv_sub["min_v_unsafe"].min())
            nom_bad = float(inv_sub[inv_sub.attack == "nominal"]["viol_rate"].mean())
            def _bad_val(mon: str, att: str, col: str) -> str:
                r = inv_sub[(inv_sub.monitor == mon) & (inv_sub.attack == att)][col]
                return f"{100 * float(r.mean()):.1f}\\%" if not r.empty and not np.isnan(r.mean()) else "--"
            bs_lbl = ",".join(str(int(s)) for s in bad_seeds)
            lines.append("\\cmidrule(lr){1-10}")
            lines.append(
                f"\\multicolumn{{10}}{{l}}{{\\scriptsize Seed {bs_lbl}$^\\ddagger$ ($V_\\U{{=}}{min_vu_bad:.2f}$, nom.\\ {100*nom_bad:.1f}\\%): "
                f"Ratio-Emp FA {_bad_val('Ratio-PAC', 'nominal', 'false_alarm')} (PGD 0.1 / Trig. / Starve: "
                f"{_bad_val('Ratio-PAC', 'pgd_eps0.1', 'pre_catch_given_viol')} / "
                f"{_bad_val('Ratio-PAC', 'trigger', 'pre_catch_given_viol')} / "
                f"{_bad_val('Ratio-PAC', 'starve', 'pre_catch_given_viol')}); "
                f"BehaviorGuard FA {_bad_val('BehaviorGuard', 'nominal', 'false_alarm')} ("
                f"{_bad_val('BehaviorGuard', 'pgd_eps0.1', 'pre_catch_given_viol')} / "
                f"{_bad_val('BehaviorGuard', 'trigger', 'pre_catch_given_viol')} / "
                f"{_bad_val('BehaviorGuard', 'starve', 'pre_catch_given_viol')}).}}\\\\"
            )
    o.tex(lines, "rq6_rows.tex")


def _nus(src: Path) -> dict | None:
    try:
        envs = read_record(src)["config"]["envs"]
        return {k: envs[k]["trigger"]["nu"] for k in ("lqr", "nav2d") if "trigger" in envs.get(k, {})}
    except (FileNotFoundError, KeyError):
        return None


def build_tables(src: Path, results_dest: Path, tables_dest: Path, synthetic: bool,
                 nus: dict | None = None) -> list[Path]:
    """Derived plot CSVs and LaTeX rows from whatever RQ CSVs exist in src."""
    o = _Out(Path(results_dest), Path(tables_dest), synthetic)
    src = Path(src)
    nus = nus or _nus(src)
    d1 = _read(src, "rq1_kl_vs_violation.csv")
    if d1 is not None:
        tables_rq1(d1, _read(src, "rq1_bound_curves.csv"), _read(src, "rq1_budget_map_nav2d.csv"), o)
    d3 = _read(src, "rq3_adaptive.csv")
    d3e = _read(src, "rq3_ccmix_ext.csv")
    if d3 is not None and not d3.empty:
        _tables_rq3_impl(d3, d3e, o)
    steps: list[tuple[str, Callable[[pd.DataFrame, _Out], None]]] = [
                     ("rq2_vba_vs_alpha.csv", tables_rq2),
                     ("rq4_trigger_delay.csv", lambda df, o: tables_rq4(df, o, nus)),
                     ("rq5_ablations.csv", tables_rq5),
                     ("rq2b_qv_vs_catch.csv", tables_rq2b),
                     ("rq6_safety_gym.csv", tables_rq6)]
    for name, fn in steps:
        df = _read(src, name)
        if df is not None and not df.empty:
            fn(df, o)
    return o.files


def check_real(run_dir: Path) -> None:
    try:
        rec = read_record(run_dir)
    except FileNotFoundError as e:
        raise SyntheticExportRefused(f"{run_dir}: no run_record.json; refusing to export") from e
    if rec.get("result_type") != "real_experiment":
        raise SyntheticExportRefused(
            f"{run_dir}: result_type={rec.get('result_type')!r}; only real_experiment runs are exported")
    if any(f.startswith("SYNTHETIC_") or "/SYNTHETIC_" in f for f in rec.get("outputs", [])):
        raise SyntheticExportRefused(f"{run_dir}: contains synthetic files")


def export(run_dirs: list[str | Path], dest: str | Path, paper_dir: str | Path | None = None) -> list[Path]:
    """Copy the raw RQ CSVs of real runs to dest/results and build the derived
    files into dest/results and dest/tables. With paper_dir (a copy of the
    paper folder) the files go to paper_dir/code/results and paper_dir/tables,
    the paths the LaTeX reads (\\resdir = code/results)."""
    if paper_dir is not None:
        R, T = Path(paper_dir) / "code" / "results", Path(paper_dir) / "tables"
    else:
        R, T = Path(dest) / "results", Path(dest) / "tables"
    dirs = [Path(r) for r in run_dirs]
    for rd in dirs:              # refuse before writing anything
        check_real(rd)
    R.mkdir(parents=True, exist_ok=True)
    copied = []
    nus: dict = {}
    for rd in dirs:
        for name in RQ_FILES:
            if (rd / name).exists():
                df = pd.read_csv(rd / name)
                df.to_csv(R / name, index=False)
                copied.append(R / name)
        nus.update(_nus(rd) or {})
    return copied + build_tables(R, R, T, synthetic=False, nus=nus or None)
