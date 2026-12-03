"""Evaluation harness: grade any solver on generated tasks, SWE-bench style.

For each task:  base repo -> setup.patch (solver's view) -> solver writes a
patch -> test.patch restores the hidden tests -> run the suite. A task is
*resolved* when every FAIL_TO_PASS test passes and no PASS_TO_PASS test breaks.

Built-in solvers
  oracle  applies the reference patch           (sanity check: must be 100 %)
  null    changes nothing                       (sanity check: must be 0 %)
  llm     asks a model (see taskfactory.llm)    (difficulty signal)
"""

from __future__ import annotations

import json
import os
import shutil
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import llm
from .edits import multi_diff
from .pipeline import generate, load_tasks
from .runner import run_tests, sandbox
from .validate import git_apply

LLM_SYSTEM = ("You are an expert software engineer fixing an issue in a repository. "
              "Reply with JSON only.")
LLM_PROMPT = """# Issue
{statement}

# Repository source files
{files}

Return a JSON object mapping each file path you change to its COMPLETE new contents,
e.g. {{"pkg/module.py": "..."}}. Change only what is needed. Do not edit tests."""


def solve_oracle(task, repo: Path) -> str:
    return task.gold_patch


def solve_null(task, repo: Path) -> str:
    return ""


def solve_llm(task, repo: Path, package_dirs) -> str:
    files = {}
    for pkg in package_dirs:
        for p in sorted((repo / pkg).rglob("*.py")):
            files[p.relative_to(repo).as_posix()] = p.read_text()
    listing = "\n\n".join(f"## {k}\n```python\n{v}\n```" for k, v in files.items())
    text = llm.complete(LLM_SYSTEM, LLM_PROMPT.format(statement=task.problem_statement,
                                                      files=listing), max_tokens=12000)
    changes = llm.extract_json(text)
    changes = {k: v for k, v in changes.items() if k in files and isinstance(v, str)}
    return multi_diff({k: files[k] for k in changes}, changes)


def grade(target, task, solver) -> dict:
    t0 = time.time()
    with sandbox(target.root) as repo:
        ok, err = git_apply(repo, task.setup_patch)
        if not ok:
            return {"id": task.instance_id, "resolved": False, "error": f"setup: {err[:200]}"}
        try:
            patch = solver(task, repo)
        except Exception as e:  # noqa: BLE001 - a failing solver is a result, not a crash
            return {"id": task.instance_id, "resolved": False, "error": f"solver: {e}"[:300]}
        ok, err = git_apply(repo, patch)
        if not ok:
            return {"id": task.instance_id, "resolved": False, "error": f"patch: {err[:200]}"}
        ok, err = git_apply(repo, task.test_patch)
        if not ok:
            return {"id": task.instance_id, "resolved": False, "error": f"tests: {err[:200]}"}
        run = run_tests(repo, test_paths=target.test_paths)
    f2p_ok = sum(1 for n in task.FAIL_TO_PASS if run.outcomes.get(n) == "passed")
    p2p_ok = sum(1 for n in task.PASS_TO_PASS if run.outcomes.get(n) == "passed")
    return {"id": task.instance_id, "strategy": task.strategy, "difficulty": task.difficulty,
            "resolved": f2p_ok == len(task.FAIL_TO_PASS) and p2p_ok == len(task.PASS_TO_PASS),
            "f2p": f"{f2p_ok}/{len(task.FAIL_TO_PASS)}", "p2p": f"{p2p_ok}/{len(task.PASS_TO_PASS)}",
            "patch_lines": patch.count("\n"), "seconds": round(time.time() - t0, 2)}


def evaluate(target, tasks_path: Path, solver_name: str, *, limit=None, workers=None, out=None):
    tasks = load_tasks(tasks_path)[:limit]
    solver = {"oracle": solve_oracle, "null": solve_null,
              "llm": lambda t, r: solve_llm(t, r, target.package_dirs)}[solver_name]
    if solver_name == "llm" and not llm.available():
        raise SystemExit("llm solver needs ANTHROPIC_API_KEY or OPENAI_API_KEY (see README)")
    with ThreadPoolExecutor(workers or min(8, os.cpu_count() or 2)) as pool:
        results = list(pool.map(lambda t: grade(target, t, solver), tasks))
    by = defaultdict(lambda: [0, 0])
    for t, r in zip(tasks, results):
        for key in ("all", f"strategy:{t.strategy}", f"difficulty:{t.difficulty}"):
            by[key][0] += r["resolved"]
            by[key][1] += 1
    summary = {"solver": solver_name, "tasks": len(tasks),
               "resolved": by["all"][0],
               "resolve_rate": round(by["all"][0] / max(1, by["all"][1]), 4),
               "breakdown": {k: {"resolved": v[0], "total": v[1],
                                 "rate": round(v[0] / v[1], 4)} for k, v in sorted(by.items())}}
    res = {"summary": summary, "results": results}
    out = out or tasks_path.parent / f"eval_{solver_name}.json"
    out.write_text(json.dumps(res, indent=2))
    return res


def repeatability(target, out_dir: Path, n: int, seeds: list[int], cache: Path) -> dict:
    """Evidence for 'repeatable' and 'different':
    - the same seed run twice yields byte-identical task files;
    - different seeds yield mostly different task sets."""
    runs = {}
    for label, seed in [(f"seed{seeds[0]}_a", seeds[0]), (f"seed{seeds[0]}_b", seeds[0])] + \
                       [(f"seed{s}", s) for s in seeds[1:]]:
        tasks, glog = generate(target, out_dir / label, n=n, seed=seed, repeats=1, cache_dir=cache)
        runs[label] = {"seed": seed, "sha256": glog["tasks_sha256"],
                       "ids": [t.instance_id for t in tasks]}
    a, b = runs[f"seed{seeds[0]}_a"], runs[f"seed{seeds[0]}_b"]
    overlaps = {}
    labels = [l for l in runs if not l.endswith("_b")]
    for i, x in enumerate(labels):
        for y in labels[i + 1:]:
            sx, sy = set(runs[x]["ids"]), set(runs[y]["ids"])
            overlaps[f"{x} vs {y}"] = round(len(sx & sy) / max(1, len(sx | sy)), 3)
    union = set().union(*(set(r["ids"]) for r in runs.values()))
    res = {"target": target.name, "same_seed_identical": a["sha256"] == b["sha256"], "same_seed_sha256": a["sha256"],
           "jaccard_between_seeds": overlaps, "distinct_tasks_across_runs": len(union),
           "tasks_per_run": n, "runs": {k: {"seed": v["seed"], "sha256": v["sha256"]}
                                        for k, v in runs.items()}}
    (out_dir / "repeatability.json").write_text(json.dumps(res, indent=2))
    return res


def materialize(target, tasks_path: Path, instance_id: str, dest: Path) -> str:
    """Write exactly what a solver gets: the repo with setup.patch applied and
    the problem statement. No gold patch, no hidden tests."""
    task = next(t for t in load_tasks(tasks_path) if t.instance_id == instance_id)
    with sandbox(target.root) as repo:
        ok, err = git_apply(repo, task.setup_patch)
        if not ok:
            raise SystemExit(err)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(repo, dest)
    (dest / "PROBLEM.md").write_text(task.problem_statement)
    return f"wrote solver view of {instance_id} to {dest}"
