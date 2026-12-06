"""Command line: python -m taskfactory generate | check | report"""

from __future__ import annotations

import argparse
import os
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(prog="taskfactory", description="Coding Task Factory")
    p.add_argument("--repo", choices=["click", "zod", "jsoncpp"], default=os.environ.get("TF_REPO", "click"))
    sub = p.add_subparsers(dest="command", required=True)
    g = sub.add_parser("generate", help="generate and validate new task packages")
    g.add_argument("--n", type=int, default=5)
    g.add_argument("--seed", type=int, default=1)
    g.add_argument("--out", type=Path, default=Path("output"))
    g.add_argument("--replay", action="store_true", help="rebuild a recorded run, without a model")
    g.add_argument("--source", type=Path, help="your own local clone, checked out at the starting commit")
    g.add_argument("--hard", nargs="?", const=1, default=0, type=int,
                   help="1: keep only tasks a small model fails; 2: fresh attempts must keep failing")
    g.add_argument("--resume", action="store_true", help="continue an interrupted run")
    c = sub.add_parser("check", help="grade existing packages with Harbor (nop and oracle)")
    c.add_argument("--out", type=Path, default=Path("output"))
    b = sub.add_parser("benchmark", help="score AI models on the tasks, through Harbor")
    b.add_argument("models", nargs="+")
    b.add_argument("--out", type=Path, default=Path("output"))
    r = sub.add_parser("report", help="write REPORT.md for a run")
    r.add_argument("--out", type=Path, default=Path("output"))
    sub.add_parser("requests", help="take a new snapshot of the library's open feature requests")
    d = sub.add_parser("doctor", help="check that this machine has everything the factory needs")
    d.set_defaults(out=None)
    a = p.parse_args()
    os.environ["TF_REPO"] = a.repo          # read by config.py, which the commands below import

    if a.command == "requests":
        from . import demand
        print(f"{demand.refresh()} open requests saved")
        return

    if a.command == "doctor":
        from . import doctor
        raise SystemExit(not doctor.check(need_model=True))
    if a.command == "benchmark":
        from . import benchmark
        from .report import build
        benchmark.run(a.out, a.models)
        print(build(a.out))
        return

    if a.command == "report":
        from .report import build
        print(build(a.out))
        return

    if a.command == "generate":
        from .pipeline import Factory
        from . import doctor
        from .report import build
        if not doctor.check(need_model=not a.replay):
            raise SystemExit(2)
        result = Factory(a.out, a.n, a.seed, a.replay, a.resume, a.hard, a.source).run()
        build(a.out)
        accepted = [t for t in result["tasks"] if t["accepted"]]
        print(f"{len(accepted)} of {a.n} tasks accepted")
        if any(t.get("interrupted") for t in result["tasks"]):
            print(f"The run was interrupted. Continue it with:\n  python -m taskfactory generate "
                  f"--n {a.n} --seed {a.seed} --out {a.out} --resume" + (f" --hard {a.hard}" if a.hard else ""))
        raise SystemExit(len(accepted) != a.n)

    from . import harbor
    bad = 0
    for folder in sorted((a.out / "tasks").iterdir()):
        rewards = {x: harbor.run(folder, x, a.out / "harbor-jobs")["reward"] for x in ("nop", "oracle")}
        ok = rewards == {"nop": 0.0, "oracle": 1.0}
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {folder.name} {rewards}")
    raise SystemExit(bad)
