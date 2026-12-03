"""Build a line -> tests map with coverage.py dynamic contexts.

Knowing exactly which tests execute a line lets the factory (a) only touch
code that is actually tested and (b) run a small, targeted test selection per
task instead of the full suite."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .runner import _nodeid, sandbox


def _context_to_nodeid(ctx: str, repo: Path) -> str | None:
    if not ctx:
        return None
    if "." not in ctx:
        return None
    classname, name = ctx.rsplit(".", 1)
    nid = _nodeid(classname, name, repo)
    return nid if ".py::" in nid else None


def build_coverage_map(repo_root: Path, package_dirs: list[str], test_paths: list[str],
                       cache_file: Path | None = None, timeout: int = 1200) -> dict:
    """Return {"lines": {relpath: {lineno: [nodeids]}}, "tests": [all nodeids]}."""
    if cache_file and cache_file.exists():
        return json.loads(cache_file.read_text())
    with sandbox(repo_root) as repo:
        rc = repo.parent / ".coveragerc"
        data_file = repo.parent / ".coverage"
        rc.write_text(
            "[run]\n"
            f"data_file = {data_file}\n"
            "dynamic_context = test_function\n"
            f"source = {','.join(str(repo / p) for p in package_dirs)}\n"
        )
        args = [sys.executable, "-m", "coverage", "run", f"--rcfile={rc}", "-m", "pytest",
                "-q", "-p", "no:cacheprovider", f"--rootdir={repo}",
                *[str(repo / p) for p in test_paths]]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0",
                   PYTHONPATH=str(repo))
        subprocess.run(args, cwd=repo.parent, env=env, capture_output=True, text=True,
                       timeout=timeout)
        import coverage  # local import: only needed here
        cov = coverage.CoverageData(basename=str(data_file))
        cov.read()
        lines: dict[str, dict[int, list[str]]] = {}
        all_tests: set[str] = set()
        for fname in cov.measured_files():
            rel = Path(fname).resolve().relative_to(repo.resolve()).as_posix()
            per_line = cov.contexts_by_lineno(fname)
            out: dict[int, list[str]] = {}
            for ln, ctxs in per_line.items():
                ids = sorted({n for c in ctxs if (n := _context_to_nodeid(c, repo))})
                if ids:
                    out[ln] = ids
                    all_tests.update(ids)
            lines[rel] = out
    result = {"lines": {k: {str(ln): v for ln, v in d.items()} for k, d in lines.items()},
              "tests": sorted(all_tests)}
    if cache_file:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(result))
    return result


def tests_for_lines(covmap: dict, relpath: str, start: int, end: int) -> list[str]:
    per = covmap["lines"].get(relpath, {})
    ids: set[str] = set()
    for ln in range(start, end + 1):
        ids.update(per.get(str(ln), []))
    return sorted(ids)


def covered_lines(covmap: dict, relpath: str) -> set[int]:
    return {int(k) for k in covmap["lines"].get(relpath, {})}
