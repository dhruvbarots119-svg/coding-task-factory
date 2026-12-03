"""Sandboxed test runner.

Each run happens in a throw-away copy of the target repo, so the original
checkout is never modified. Results are read from pytest's JUnit XML report,
giving a per-test pass/fail map instead of a single exit code."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".pytest_cache",
                                ".tox", ".nox", "build", "dist", "*.egg-info")


@dataclass
class TestRun:
    outcomes: dict[str, str] = field(default_factory=dict)   # nodeid -> passed/failed/error/skipped
    messages: dict[str, str] = field(default_factory=dict)   # nodeid -> first failure line(s)
    returncode: int = 0
    duration: float = 0.0
    collection_error: bool = False
    stdout_tail: str = ""

    def failed(self) -> set[str]:
        return {k for k, v in self.outcomes.items() if v in ("failed", "error")}

    def passed(self) -> set[str]:
        return {k for k, v in self.outcomes.items() if v == "passed"}


@contextmanager
def sandbox(repo_root: Path, edits: dict[str, str] | None = None):
    """Yield a temporary copy of the repo with `edits` (relpath -> new text) applied."""
    tmp = Path(tempfile.mkdtemp(prefix="ctf-"))
    dst = tmp / "repo"
    shutil.copytree(repo_root, dst, ignore=IGNORE)
    for rel, text in (edits or {}).items():
        (dst / rel).write_text(text, encoding="utf-8")
    try:
        yield dst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _nodeid(classname: str, name: str, repo: Path) -> str:
    """Convert JUnit classname 'tests.test_more.ChunkedTests' + name into a
    pytest node id 'tests/test_more.py::ChunkedTests::test_even'."""
    parts = classname.split(".")
    for i in range(len(parts), 0, -1):
        candidate = Path(*parts[:i]).with_suffix(".py")
        if (repo / candidate).exists():
            rest = parts[i:]
            return "::".join([candidate.as_posix(), *rest, name])
    return f"{classname}::{name}"


def run_tests(repo: Path, test_ids: list[str] | None = None, *, timeout: int = 300,
              test_paths: list[str] | None = None) -> TestRun:
    """Run pytest in `repo` (a sandbox copy) and return per-test outcomes."""
    report = repo.parent / "junit.xml"
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
            f"--rootdir={repo}", f"--junitxml={report}", "-o", "junit_family=xunit1"]
    if test_ids:
        args += [str(repo / t) if "::" not in t else f"{repo}/{t}" for t in test_ids]
    else:
        args += [str(repo / p) for p in (test_paths or ["tests"])]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0",
               PYTHONPATH=str(repo))
    t0 = time.time()
    try:
        proc = subprocess.run(args, cwd=repo.parent, env=env, capture_output=True,
                              text=True, timeout=timeout)
        rc, out = proc.returncode, proc.stdout + proc.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -9, f"TIMEOUT after {timeout}s\n{e.stdout or ''}"
    run = TestRun(returncode=rc, duration=time.time() - t0, stdout_tail=out[-3000:])
    if rc in (2, 3, 4) or not report.exists():
        run.collection_error = True
    if report.exists():
        root = ET.parse(report).getroot()
        for tc in root.iter("testcase"):
            nid = _nodeid(tc.get("classname", ""), tc.get("name", ""), repo)
            outcome, msg = "passed", ""
            for child in tc:
                if child.tag in ("failure", "error"):
                    outcome = "failed" if child.tag == "failure" else "error"
                    msg = (child.get("message") or child.text or "").strip()
                    break
                if child.tag == "skipped":
                    outcome = "skipped"
            # a test reported twice (e.g. subtests) keeps its worst outcome
            prev = run.outcomes.get(nid)
            if prev in ("failed", "error"):
                continue
            run.outcomes[nid] = outcome
            if msg:
                run.messages[nid] = msg[:1500]
        report.unlink()
    return run
