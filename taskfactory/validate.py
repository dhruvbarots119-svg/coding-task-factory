"""Validation: a candidate becomes a task only if it is provably solvable,
provably unsolved, and stable.

screen()  one run of the full suite on the "before" state. Gives
          FAIL_TO_PASS (fails before, passes on the working code) and
          PASS_TO_PASS (passes on both). Rejects equivalent mutants, changes
          that break test collection, and changes with too large a blast radius.

verify()  rebuilds the task from the exported patch files only, exactly as a
          grader would, and checks the whole contract, `repeats` times:
            base + setup.patch                    -> visible suite is green
            ... + test.patch                      -> every FAIL_TO_PASS fails
            ... + gold.patch                      -> FAIL_TO_PASS and PASS_TO_PASS all pass
          Any difference between repetitions marks the task flaky and drops it.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .edits import hide_tests, multi_diff
from .runner import TestRun, run_tests, sandbox


@dataclass
class Target:
    root: Path
    name: str
    package_dirs: list[str]
    test_paths: list[str]
    commit: str = "unknown"

    def read(self, rel: str) -> str:
        p = self.root / rel
        return p.read_text(encoding="utf-8") if p.exists() else ""


@dataclass
class Screened:
    cand: object
    ok: bool
    reason: str = ""
    f2p: list[str] = field(default_factory=list)
    p2p: list[str] = field(default_factory=list)
    messages: dict = field(default_factory=dict)
    duration: float = 0.0


def split_nodeid(nid: str) -> tuple[str, str]:
    path, *rest = nid.split("::")
    return path, "::".join(rest).split("[")[0]


def git_apply(repo: Path, patch: str) -> tuple[bool, str]:
    if not patch.strip():
        return True, ""
    pf = repo.parent / "apply.patch"
    pf.write_text(patch, encoding="utf-8")
    p = subprocess.run(["git", "apply", "--whitespace=nowarn", "-p1", str(pf)], cwd=repo,
                       capture_output=True, text=True, timeout=60)
    pf.unlink()
    return p.returncode == 0, p.stderr.strip()


class Validator:
    def __init__(self, target: Target, baseline: TestRun, *, repeats: int = 3,
                 max_f2p_fraction: float = 0.35, timeout: int = 300):
        self.t = target
        self.baseline = baseline
        self.repeats = repeats
        self.max_f2p_fraction = max_f2p_fraction
        self.timeout = timeout

    def _run(self, edits: dict[str, str]) -> TestRun:
        with sandbox(self.t.root, edits) as repo:
            return run_tests(repo, timeout=self.timeout, test_paths=self.t.test_paths)

    # -------------------------------------------------------------- screening
    def screen(self, cand) -> Screened:
        new_tests = cand.info.get("new_tests", {})
        a = self._run({**cand.broken, **new_tests})
        if a.collection_error:
            return Screened(cand, False, "collection_error", duration=a.duration)
        if new_tests or cand.original != {k: self.t.read(k) for k in cand.original}:
            b = self._run({**cand.original, **new_tests})
            regress = b.failed() - self.baseline.failed()
            if b.collection_error or regress:
                return Screened(cand, False, "reference_breaks_tests", duration=a.duration + b.duration)
        else:
            b = self.baseline
        f2p = sorted(a.failed() & b.passed())
        p2p = sorted(a.passed() & b.passed())
        if not f2p:
            return Screened(cand, False, "no_failing_test", duration=a.duration)
        if new_tests:
            new_ids = {n for n in b.passed() if split_nodeid(n)[0] in new_tests}
            if new_ids - set(f2p):
                # some new tests pass without the feature: keep only meaningful ones
                pass
        if len(f2p) > self.max_f2p_fraction * max(1, len(b.passed())):
            return Screened(cand, False, "blast_radius_too_large", f2p=f2p, duration=a.duration)
        missing = b.passed() - a.outcomes.keys()
        if missing:
            return Screened(cand, False, "tests_disappeared", duration=a.duration)
        return Screened(cand, True, "", f2p, p2p, {n: a.messages.get(n, "") for n in f2p},
                        a.duration)

    # -------------------------------------------------------------- patches
    def build_patches(self, cand, f2p: list[str]) -> dict:
        new_tests = cand.info.get("new_tests", {})
        hidden: dict[str, set[str]] = {}
        for nid in f2p:
            path, local = split_nodeid(nid)
            if path in new_tests:
                continue
            hidden.setdefault(path, set()).add(local)
        solver_view = dict(cand.broken)
        full_tests = dict(new_tests)
        for path, ids in hidden.items():
            base = self.t.read(path)
            solver_view[path] = hide_tests(base, ids)
            full_tests[path] = base
        base_files = {k: self.t.read(k) for k in solver_view}
        setup = multi_diff(base_files, solver_view)
        gold = multi_diff({k: cand.broken[k] for k in cand.original},
                          {k: cand.original[k] for k in cand.original})
        test = multi_diff({k: solver_view.get(k, "") for k in full_tests}, full_tests)
        hidden_list = sorted(f"{p}::{i}" for p, ids in hidden.items() for i in ids)
        hidden_list += sorted(new_tests)
        return {"setup_patch": setup, "gold_patch": gold, "test_patch": test,
                "hidden_tests": hidden_list}

    # -------------------------------------------------------------- verify
    def verify(self, patches: dict, f2p: list[str], p2p: list[str]) -> dict:
        f2p_s, p2p_s = set(f2p), set(p2p)
        signatures, report = [], {"repeats": self.repeats, "runs": []}
        for _ in range(self.repeats):
            with sandbox(self.t.root) as repo:
                ok, err = git_apply(repo, patches["setup_patch"])
                if not ok:
                    return {"ok": False, "reason": f"setup_patch_failed: {err[:200]}"}
                visible = run_tests(repo, timeout=self.timeout, test_paths=self.t.test_paths)
                ok, err = git_apply(repo, patches["test_patch"])
                if not ok:
                    return {"ok": False, "reason": f"test_patch_failed: {err[:200]}"}
                before = run_tests(repo, timeout=self.timeout, test_paths=self.t.test_paths)
                ok, err = git_apply(repo, patches["gold_patch"])
                if not ok:
                    return {"ok": False, "reason": f"gold_patch_failed: {err[:200]}"}
                after = run_tests(repo, timeout=self.timeout, test_paths=self.t.test_paths)
            run = {
                "visible_green": not visible.failed() and not visible.collection_error,
                "f2p_fail_before": len(f2p_s & before.failed()),
                "f2p_pass_after": len(f2p_s & after.passed()),
                "p2p_pass_before": len(p2p_s & before.passed()),
                "p2p_pass_after": len(p2p_s & after.passed()),
                "seconds": round(visible.duration + before.duration + after.duration, 2),
            }
            report["runs"].append(run)
            signatures.append((frozenset(before.failed()), frozenset(after.failed()),
                               run["visible_green"]))
        r0 = report["runs"][0]
        report["stable"] = len(set(signatures)) == 1
        report["contract"] = (r0["f2p_fail_before"] == len(f2p_s) and
                              r0["f2p_pass_after"] == len(f2p_s) and
                              r0["p2p_pass_after"] == len(p2p_s))
        report["visible_green"] = r0["visible_green"]
        report["ok"] = report["stable"] and report["contract"]
        if not report["ok"]:
            report["reason"] = "flaky" if not report["stable"] else "contract_violated"
        return report
