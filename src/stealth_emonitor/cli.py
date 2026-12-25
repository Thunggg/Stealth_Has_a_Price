"""Command-line interface: ``stealth-emonitor <command>``.

  check-certificates --config C     verify Def. 4.1 for every benchmark in C
  budget --config C --env E         print the stealth budget at x0 (Alg. 1)
  run --config C [--stage S] [--rq RQ ...] [--out outputs]
  aggregate RUN_DIR
  previews RUN_DIR
  export RUN_DIR [RUN_DIR ...] --dest DIR    (real_experiment runs only)
  theory-checks                     run the closed-form checks of Sec. 6
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .utils.io import load_config


def _stages(cfg: dict, rqs: list[str] | None) -> list[str]:
    return rqs or cfg.get("stages") or ["rq1", "rq2", "rq2b", "rq3", "rq4", "rq5"]


def cmd_check(a) -> int:
    from .experiments.common import build
    from .methods.certificates import decrease_bound, kappa_U

    cfg = load_config(a.config)
    for k, e in cfg["envs"].items():
        b = build(e)
        for c, V in b.certs.items():
            print(json.dumps(dict(env=k, cert=c, n_states=b.chain.n, V0=float(V[b.chain.x0]),
                                  h0=float(b.certs["h"][b.chain.x0]),
                                  kappa_minus=decrease_bound(b.chain, V),
                                  kappa_U=kappa_U(b.chain, V), valid=True)))
    return 0


def cmd_budget(a) -> int:
    from .experiments.common import build
    from .methods.stealth_budget import stealth_budget_map

    cfg = load_config(a.config)
    b = build(cfg["envs"][a.env])
    for c, V in b.certs.items():
        sb = stealth_budget_map(V, b.chain)
        x0 = b.chain.x0
        assert sb.beta_h is not None
        print(json.dumps(dict(env=a.env, cert=c, beta_V_x0=float(sb.beta_V[x0]),
                              beta_h_x0=float(sb.beta_h[x0]))))
    return 0


def cmd_run(a) -> int:
    from .experiments.runner import run_experiment

    cfg = load_config(a.config)
    if a.stage == "prepare":
        from .experiments.common import build
        for k in {e for rq in _stages(cfg, a.rq) for e in _envs_of(cfg, rq)}:
            build(cfg["envs"][k])
        print("prepare: all certificates valid")
        return 0
    if a.stage == "evaluate":
        if not a.run_dir:
            print("--run-dir is required for --stage evaluate", file=sys.stderr)
            return 2
        from .experiments.aggregate import aggregate_dir
        from .experiments.plot_previews import previews
        for p in aggregate_dir(a.run_dir) + previews(a.run_dir):
            print(p)
        return 0
    out = run_experiment(cfg, _stages(cfg, a.rq), a.out, run_id=a.run_id)
    print(out)
    return 0


def _envs_of(cfg: dict, rq: str) -> list[str]:
    rc = cfg.get(rq, {})
    if rq == "rq1":
        return rc.get("envs", [])
    if rq == "rq2b":
        return [rc["env"]]
    if rq == "rq5":
        return [rc["grid_env"]] + [e for e, _ in rc.get("dab_cases", [])]
    if rq == "rq6":
        return []
    return [e for e, _ in rc.get("cases", [])]


def cmd_aggregate(a) -> int:
    from .experiments.aggregate import aggregate_dir
    for p in aggregate_dir(a.run_dir):
        print(p)
    return 0


def cmd_previews(a) -> int:
    from .experiments.plot_previews import previews
    for p in previews(a.run_dir, a.output):
        print(p)
    return 0


def cmd_export(a) -> int:
    from .experiments.export_paper_data import SyntheticExportRefused, export
    try:
        for p in export(a.run_dirs, a.dest, paper_dir=a.paper_dir):
            print(p)
    except SyntheticExportRefused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 3
    return 0


def cmd_theory(a) -> int:
    from .theory.checks import run_all
    from .utils.provenance import RunRecord
    rec = RunRecord(config={"theory_checks": "small instances, see theory/checks.py",
                            "note": "theory checks on small chains, not paper results"},
                    result_type="synthetic_smoke_test", seeds=[0])
    rec.run_id = "theory_checks"
    out = Path(a.out) / rec.run_id
    out.mkdir(parents=True, exist_ok=True)
    res = run_all()
    (out / "theory_checks.json").write_text(json.dumps(res, indent=1, default=str))
    rec.outputs = ["theory_checks.json"]
    rec.finish(out)
    for r in res:
        print(json.dumps({"name": r["name"], "passed": r["passed"], "kind": r["kind"]}))
    return 0 if all(r["passed"] for r in res) else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="stealth-emonitor")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check-certificates")
    p.add_argument("--config", required=True)
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("budget")
    p.add_argument("--config", required=True)
    p.add_argument("--env", required=True)
    p.set_defaults(fn=cmd_budget)
    p = sub.add_parser("run")
    p.add_argument("--config", required=True)
    p.add_argument("--stage", choices=["prepare", "run", "evaluate"], default="run")
    p.add_argument("--rq", nargs="+")
    p.add_argument("--out", default="outputs")
    p.add_argument("--run-id")
    p.add_argument("--run-dir")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("aggregate")
    p.add_argument("run_dir")
    p.set_defaults(fn=cmd_aggregate)
    p = sub.add_parser("previews")
    p.add_argument("run_dir")
    p.add_argument("--output", default=None, help="directory for the PNGs (default: run_dir)")
    p.set_defaults(fn=cmd_previews)
    p = sub.add_parser("export")
    p.add_argument("run_dirs", nargs="+")
    p.add_argument("--dest", default="paper_export")
    p.add_argument("--paper-dir", default=None,
                   help="a COPY of the paper folder; results go to <paper-dir>/code/results and tables to <paper-dir>/tables")
    p.set_defaults(fn=cmd_export)
    p = sub.add_parser("theory-checks")
    p.add_argument("--out", default="outputs")
    p.set_defaults(fn=cmd_theory)
    a = ap.parse_args(argv)
    return int(a.fn(a))


if __name__ == "__main__":
    sys.exit(main())
