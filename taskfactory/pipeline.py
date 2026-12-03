"""End-to-end generation pipeline.

    index repo -> per-test coverage map -> baseline run
      -> strategies propose candidates -> dedupe -> seeded, stratified order
      -> screen (parallel) -> statement -> build patches -> verify x N
      -> export tasks.jsonl + one folder per task + generation log

Everything that decides *which* tasks come out is driven by the seed and by
the candidate order, never by timing, so the same seed on the same commit
gives byte-identical task files."""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .coverage_map import build_coverage_map
from .repo import git_commit, index_repo
from .runner import run_tests, sandbox
from .statements import LEVELS, bug_statement, feature_statement, llm_statement
from .strategies import STRATEGIES
from .tasks import Task
from .validate import Target, Validator

DEFAULT_MIX = {"feature_removal": 0.45, "bug_injection": 0.55, "llm_feature": 0.0}


def log(msg: str):
    print(f"[taskfactory] {msg}", flush=True)


def load_target(root: Path, package_dirs: list[str], test_paths: list[str], name=None) -> Target:
    root = root.resolve()
    return Target(root=root, name=name or root.name, package_dirs=package_dirs,
                  test_paths=test_paths, commit=git_commit(root))


def prepare(target: Target, cache_dir: Path):
    """Index, coverage map and baseline run (cached per commit)."""
    index = index_repo(target.root, target.package_dirs)
    src_hash = hashlib.sha256()
    for rel in sorted({f.module_path for f in index.functions}):
        src_hash.update((target.root / rel).read_bytes())
    for tp in target.test_paths:
        for p in sorted((target.root / tp).rglob("*.py")):
            src_hash.update(p.read_bytes())
    fingerprint = src_hash.hexdigest()[:12]
    if target.commit == "unknown":
        target.commit = f"content-{fingerprint}"
    cache_dir.mkdir(parents=True, exist_ok=True)
    covmap = build_coverage_map(target.root, target.package_dirs, target.test_paths,
                                cache_file=cache_dir / f"{target.name}-{fingerprint}-cov.json")
    with sandbox(target.root) as repo:
        baseline = run_tests(repo, test_paths=target.test_paths)
    if baseline.collection_error:
        raise SystemExit("baseline test run failed to collect; fix the target's test setup first")
    sources = {rel: (target.root / rel).read_text(encoding="utf-8")
               for rel in {f.module_path for f in index.functions}}
    return index, covmap, baseline, sources


def stratified_order(cands, rng: random.Random, mix: dict[str, float]):
    """Interleave candidates so consecutive picks spread over strategies,
    modules and functions, in proportions given by `mix`."""
    buckets: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for c in cands:
        # bucket by module and by bug family / feature size, so one module or one
        # mutation operator cannot dominate the sample
        buckets[c.strategy][f"{c.module_path}|{c.kind.split(':')[0]}"].append(c)
    per_strategy = {}
    for s, mods in buckets.items():
        for lst in mods.values():
            rng.shuffle(lst)
        order = sorted(mods)
        rng.shuffle(order)
        seq, i = [], 0
        while any(mods[m] for m in order):
            m = order[i % len(order)]
            if mods[m]:
                seq.append(mods[m].pop())
            i += 1
        per_strategy[s] = seq
    weights = {s: mix.get(s, 0) for s in per_strategy if mix.get(s, 0) > 0}
    credit = {s: 0.0 for s in weights}
    out = []
    while any(per_strategy[s] for s in weights):
        for s in weights:
            credit[s] += weights[s]
        s = max((s for s in weights if per_strategy[s]), key=lambda s: (credit[s], s))
        credit[s] -= 1
        out.append(per_strategy[s].pop(0))
    return out


def difficulty(cand, f2p, gold_patch, level) -> tuple[float, str]:
    from .edits import diff_stats
    added, removed = diff_stats(gold_patch)
    if cand.strategy == "feature_removal":
        funcs = cand.info["functions"]
        score = (0.8 * (len(funcs) - 1) + 0.12 * added
                 + 0.25 * sum(f["complexity"] for f in funcs) + 0.3 * math.log2(1 + len(f2p)))
    elif cand.strategy == "bug_injection":
        fam_bonus = {"boundary": 0.6, "const": 0.8, "minmax": 0.3, "arith": 0.3,
                     "logic": 0.4, "negate": 0.2, "not": 0.2}[cand.info["family"]]
        score = 1.3 * level + 0.25 * cand.info["complexity"] + fam_bonus + (0.5 if len(f2p) == 1 else 0)
    else:
        score = 0.12 * added + 1.0
    tier = "easy" if score < 2.0 else "medium" if score < 3.5 else "hard"
    return round(score, 2), tier


def generate(target: Target, out_dir: Path, *, n: int = 50, seed: int = 42,
             strategies=("feature_removal", "bug_injection"), mix=None, repeats: int = 3,
             max_per_function: int = 2, workers: int | None = None, cache_dir: Path | None = None):
    t0 = time.time()
    mix = dict(DEFAULT_MIX, **(mix or {}))
    if "llm_feature" in strategies and not mix.get("llm_feature"):
        mix["llm_feature"] = 0.2
    workers = workers or min(8, os.cpu_count() or 2)
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    index, covmap, baseline, sources = prepare(target, cache_dir or out_dir / "cache")
    log(f"{target.name}@{target.commit[:12]}: {len(index.functions)} functions, "
        f"{len(baseline.outcomes)} tests, baseline failing={len(baseline.failed())}")

    validator = Validator(target, baseline, repeats=repeats)
    cands, seen = [], set()
    for s in strategies:
        strat = STRATEGIES[s](index, sources, covmap, **({"repo_root": target.root}
                                                          if s == "llm_feature" else {}))
        for c in strat.candidates(random.Random(f"{seed}-{s}")):
            if c.key in seen:
                continue
            seen.add(c.key)
            cands.append(c)
    by_strategy = Counter(c.strategy for c in cands)
    log(f"candidates: {dict(by_strategy)}")
    ordered = stratified_order(cands, rng, mix)

    tasks: list[Task] = []
    rejected = Counter()
    test_gaps = []          # mutants no test catches: useful feedback for the target repo
    per_function = Counter()
    level_rng = random.Random(f"{seed}-levels")
    batch = max(4, workers * 2)
    pos = 0
    with ThreadPoolExecutor(workers) as pool:
        while len(tasks) < n and pos < len(ordered):
            chunk = []
            while len(chunk) < batch and pos < len(ordered):
                c = ordered[pos]
                pos += 1
                if any(per_function[t] >= max_per_function for t in c.targets):
                    rejected["diversity_cap"] += 1
                    continue
                chunk.append(c)
            screened = list(pool.map(validator.screen, chunk))
            prepared = []
            for sc in screened:
                if not sc.ok:
                    rejected[sc.reason] += 1
                    if sc.reason == "no_failing_test" and sc.cand.strategy == "bug_injection":
                        test_gaps.append({"function": sc.cand.targets[0], "change": sc.cand.kind,
                                          "line": sc.cand.info["line"]})
                    continue
                c = sc.cand
                if any(per_function[t] >= max_per_function for t in c.targets):
                    rejected["diversity_cap"] += 1
                    continue
                if len(tasks) + len(prepared) >= n:
                    break
                for t in c.targets:
                    per_function[t] += 1
                patches = validator.build_patches(c, sc.f2p)
                prepared.append((sc, patches))
            reports = list(pool.map(lambda sp: validator.verify(sp[1], sp[0].f2p, sp[0].p2p),
                                    prepared))
            for (sc, patches), rep in zip(prepared, reports):
                c = sc.cand
                if not rep["ok"]:
                    rejected[rep.get("reason", "verify_failed").split(":")[0]] += 1
                    for t in c.targets:
                        per_function[t] -= 1
                    continue
                level = 0
                if c.strategy == "feature_removal":
                    title, stmt = feature_statement(c, sc.f2p)
                elif c.strategy == "bug_injection":
                    level = level_rng.choices([0, 1, 2], weights=[0.35, 0.35, 0.3])[0]
                    title, stmt = bug_statement(c, sc.f2p, sc.messages, target.root, level)
                else:
                    title, stmt = llm_statement(c)
                score, tier = difficulty(c, sc.f2p, patches["gold_patch"], level)
                from .edits import diff_stats
                added, removed = diff_stats(patches["gold_patch"])
                short = {"feature_removal": "feat", "bug_injection": "bug", "llm_feature": "llm"}[c.strategy]
                tasks.append(Task(
                    instance_id=f"{target.name}__{short}-{c.key}", repo=target.name,
                    base_commit=target.commit, strategy=c.strategy, kind=c.kind,
                    targets=c.targets, module_path=c.module_path, title=title,
                    problem_statement=stmt, setup_patch=patches["setup_patch"],
                    gold_patch=patches["gold_patch"], test_patch=patches["test_patch"],
                    FAIL_TO_PASS=sc.f2p, PASS_TO_PASS=sc.p2p,
                    hidden_tests=patches["hidden_tests"], difficulty=tier,
                    difficulty_score=score,
                    metrics={"gold_lines_added": added, "gold_lines_removed": removed,
                             "n_fail_to_pass": len(sc.f2p), "n_pass_to_pass": len(sc.p2p),
                             "n_hidden_tests": len(patches["hidden_tests"]),
                             "disclosure": LEVELS[level] if c.strategy == "bug_injection" else None},
                    validation={"stable": rep["stable"], "repeats": rep["repeats"],
                                "visible_suite_green": rep["visible_green"],
                                "fail_before": f"{rep['runs'][0]['f2p_fail_before']}/{len(sc.f2p)}",
                                "pass_after": f"{rep['runs'][0]['f2p_pass_after']}/{len(sc.f2p)}",
                                "p2p_kept": f"{rep['runs'][0]['p2p_pass_after']}/{len(sc.p2p)}"},
                    seed=seed))
            log(f"screened {pos}/{len(ordered)} candidates -> {len(tasks)} tasks")

    tasks = tasks[:n]
    export(tasks, out_dir)
    gen_log = {
        "target": target.name, "commit": target.commit, "seed": seed, "requested": n,
        "produced": len(tasks), "candidates_total": len(cands),
        "candidates_by_strategy": dict(by_strategy), "candidates_examined": pos,
        "rejections": dict(rejected), "repeats": repeats, "seconds": round(time.time() - t0, 1),
        "baseline_tests": len(baseline.outcomes),
        "test_gaps": test_gaps,
        "tasks_sha256": hashlib.sha256((out_dir / "tasks.jsonl").read_bytes()).hexdigest(),
    }
    (out_dir / "generation_log.json").write_text(json.dumps(gen_log, indent=2))
    log(f"done: {len(tasks)} tasks in {gen_log['seconds']}s -> {out_dir}")
    return tasks, gen_log


def export(tasks: list[Task], out_dir: Path):
    with open(out_dir / "tasks.jsonl", "w", encoding="utf-8") as fh:
        for t in tasks:
            fh.write(t.to_json() + "\n")
    tdir = out_dir / "tasks"
    tdir.mkdir(exist_ok=True)
    for t in tasks:
        d = tdir / t.instance_id
        d.mkdir(exist_ok=True)
        (d / "problem.md").write_text(t.problem_statement, encoding="utf-8")
        (d / "setup.patch").write_text(t.setup_patch, encoding="utf-8")
        (d / "gold.patch").write_text(t.gold_patch, encoding="utf-8")
        (d / "test.patch").write_text(t.test_patch, encoding="utf-8")
        meta = {k: v for k, v in json.loads(t.to_json()).items()
                if k not in ("problem_statement", "setup_patch", "gold_patch", "test_patch")}
        (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_tasks(path: Path) -> list[Task]:
    return [Task.from_dict(json.loads(l)) for l in path.read_text().splitlines() if l.strip()]
