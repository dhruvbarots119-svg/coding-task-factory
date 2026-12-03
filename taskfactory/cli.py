"""Command line interface.

    python -m taskfactory generate --repo PATH --package PKG [--tests tests] --n 60 --seed 42 --out out/run
    python -m taskfactory evaluate --tasks out/run/tasks.jsonl --repo PATH --solver oracle|null|llm
    python -m taskfactory repeatability --repo PATH --package PKG --n 30 --seeds 1 2 3
    python -m taskfactory report --run out/run
    python -m taskfactory materialize --tasks out/run/tasks.jsonl --repo PATH --id ID --dest DIR
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def _target(a):
    from .pipeline import load_target
    return load_target(Path(a.repo), a.package, a.tests, a.name)


def main(argv=None):
    p = argparse.ArgumentParser(prog="taskfactory", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def target_args(sp):
        sp.add_argument("--repo", required=True, help="path to the target repository")
        sp.add_argument("--package", nargs="+", required=True, help="package dir(s) to mine")
        sp.add_argument("--tests", nargs="+", default=["tests"], help="test dir(s)")
        sp.add_argument("--name", default=None, help="short repo name for instance ids")

    g = sub.add_parser("generate", help="generate and validate tasks")
    target_args(g)
    g.add_argument("--n", type=int, default=50)
    g.add_argument("--seed", type=int, default=42)
    g.add_argument("--out", default="out/run")
    g.add_argument("--strategies", nargs="+", default=["feature_removal", "bug_injection"])
    g.add_argument("--repeats", type=int, default=3)
    g.add_argument("--workers", type=int, default=None)
    g.add_argument("--cache", default="out/cache")

    e = sub.add_parser("evaluate", help="grade a solver on generated tasks")
    target_args(e)
    e.add_argument("--tasks", required=True)
    e.add_argument("--solver", default="oracle", choices=["oracle", "null", "llm"])
    e.add_argument("--out", default=None)
    e.add_argument("--limit", type=int, default=None)
    e.add_argument("--workers", type=int, default=None)

    r = sub.add_parser("repeatability", help="same seed twice + different seeds")
    target_args(r)
    r.add_argument("--n", type=int, default=30)
    r.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    r.add_argument("--out", default="out/repeatability")
    r.add_argument("--cache", default="out/cache")

    rp = sub.add_parser("report", help="build the HTML report for a run")
    rp.add_argument("--run", required=True)
    rp.add_argument("--extra", nargs="*", default=[], help="extra json evidence files")

    m = sub.add_parser("materialize", help="write the solver's view of one task to a folder")
    target_args(m)
    m.add_argument("--tasks", required=True)
    m.add_argument("--id", required=True)
    m.add_argument("--dest", required=True)

    a = p.parse_args(argv)

    if a.cmd == "generate":
        from .pipeline import generate
        generate(_target(a), Path(a.out), n=a.n, seed=a.seed, strategies=a.strategies,
                 repeats=a.repeats, workers=a.workers, cache_dir=Path(a.cache))
    elif a.cmd == "evaluate":
        from .evaluate import evaluate
        res = evaluate(_target(a), Path(a.tasks), a.solver, limit=a.limit, workers=a.workers,
                       out=Path(a.out) if a.out else None)
        print(json.dumps(res["summary"], indent=2))
    elif a.cmd == "repeatability":
        from .evaluate import repeatability
        print(json.dumps(repeatability(_target(a), Path(a.out), a.n, a.seeds, Path(a.cache)),
                         indent=2))
    elif a.cmd == "report":
        from .report import build_report
        print(build_report(Path(a.run), [Path(x) for x in a.extra]))
    elif a.cmd == "materialize":
        from .evaluate import materialize
        print(materialize(_target(a), Path(a.tasks), a.id, Path(a.dest)))


if __name__ == "__main__":
    main()
