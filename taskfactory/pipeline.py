"""Turns the variation plan into accepted task packages."""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import author, benchmark, demand, harbor, mutate, sandbox
from .config import REPO, Slot, variation_plan
from .llm import ModelUnavailable, Session, model, provider
from .source import EditError, Source

MAX_PROPOSALS = 6       # ideas tried per slot before giving up
MAX_ROUNDS = 6          # rounds of corrections per idea
MIN_KILL_RATE = 0.8     # share of broken solutions the tests must catch
MIN_TESTS = 8
MAX_RIVALS = 2          # tries a small model gets at a hard task
MAX_FRESH = 4           # fresh attempts at level 2
RIVAL = os.environ.get("TF_RIVAL_MODEL", "claude-haiku-5-5")
STABLE_RUNS = 5         # extra runs in which every feature test must pass


class Rejected(Exception):
    """The current idea did not survive validation."""


class Factory:
    def __init__(self, out: Path, n: int, seed: int, replay: bool = False,
                 resume: bool = False, hard: int = 0, source: Path | None = None):
        self.out, self.n, self.seed, self.replay = out, n, seed, replay
        self.resume, self.hard = resume, hard
        self.rivals = threading.Semaphore(2)
        self.src = Source(source or Path(".cache") / REPO.name, supplied=source is not None)
        self.lock = threading.Lock()
        self.taken: list[str] = []
        self.requests = demand.load()
        self.claimed: set[int] = set()
        self.existing: list[str] = []
        self.heads: dict[str, str] = {}

    def newest(self) -> str:
        """The newest upstream commit the clone knows."""
        return self.heads.get("origin/main") or self.heads.get("origin/master") or REPO.base_commit

    def log(self, slot: Slot, events: list, message: str, **data) -> None:
        events.append({"event": message, **data})
        print(f"[{slot.index}] {message}", flush=True)

    # ---------------------------------------------------------------- one idea

    def check(self, changed, tests, name):
        """Run the new tests with and without the solution, and the old suite with it."""
        test_path = f"{REPO.tests}/{name}"
        before = sandbox.run_tests({test_path: tests}, test_path)
        after = sandbox.run_tests({**changed, test_path: tests}, test_path)
        old = sandbox.run_tests(changed, REPO.tests)
        return {
            "failing": {k: v[1] for k, v in after.items() if v[0] != "passed"},
            "not_new": [k for k, v in before.items() if v[0] == "passed"],
            "broken": {t: old.get(t, ["missing", ""])[1] for t in self.existing
                       if old.get(t, [""])[0] != "passed"},
            "fail_to_pass": sorted(k for k, v in after.items() if v[0] == "passed"
                                   and before.get(k, [""])[0] != "passed"),
        }

    def build(self, ask: Session, slot: Slot, events: list) -> dict:
        """Propose, write and prove one task. Raises Rejected if it cannot be proven."""
        src = self.src
        with self.lock:
            avoid = list(self.taken)
        idea = author.propose(ask, src, slot, self.requests, avoid)
        number = idea["request"]
        with self.lock:
            repeated = number in self.claimed
            self.claimed.add(number)
            self.taken.append(f"#{number} {idea['title']}: {idea['behaviour'][:300]}")
        self.log(slot, events, f"idea: {idea['title']}", new_names=idea["new_names"], request=number)
        if number not in self.requests or repeated:
            raise Rejected(f"request {number} is " + ("already used" if repeated else "not a listed request"))
        idea["new_names"], upstream = src.novelty(idea["new_names"], self.heads)
        if upstream or not idea["new_names"]:
            raise Rejected(f"may already exist upstream: {upstream or 'no new public name'}")

        found = author.already_exists(ask, src, idea, src.changelog(self.newest()))
        if found["exists"]:
            raise Rejected(f"{REPO.name} already offers this: {found['where']}")

        requirement = author.write_requirement(ask, src, slot, idea)
        name = REPO.test_name.format(idea["slug"].replace("-", "_"))
        reply = author.write_solution(ask, src, slot, requirement)
        changed: dict[str, str] = {}
        for attempt in range(3):
            try:
                changed = src.tidy(src.apply_edits(reply, changed))
                break
            except EditError as e:
                self.log(slot, events, "solution edits did not apply", error=str(e)[:500])
                if attempt == 2:
                    raise Rejected("solution edits never applied") from e
                reply = author.fix_solution(ask, src, slot, requirement, changed,
                                            f"None of these edits were applied:\n{reply[:20000]}\n"
                                            f"because:\n{e}\nSend all edits again, corrected.")
        tests = author.write_tests(ask, src, slot, requirement)

        requirement, changed, tests, r = self.settle(ask, slot, events, requirement, changed, tests, name)
        rival = None
        if slot.hard:
            draft = {"title": idea["title"], "area": slot.area, "kind": idea["kind"],
                     "request": self.requests[number], "test_file": name, "pass_to_pass": self.existing}
            requirement, changed, tests, r, rival = self.sharpen(
                ask, slot, events, requirement, changed, tests, name, r, draft)
        if len(r["fail_to_pass"]) < MIN_TESTS:
            raise Rejected(f"only {len(r['fail_to_pass'])} feature tests")

        mutation = self.mutation(changed, tests, name)
        rate = mutation["caught"] / max(1, mutation["total"])
        self.log(slot, events, f"final mutation score: {mutation['caught']}/{mutation['total']}",
                 survivors=mutation["survivors"])
        if rate < MIN_KILL_RATE:
            raise Rejected(f"tests catch only {rate:.0%} of broken solutions")

        path = f"{REPO.tests}/{name}"
        for _ in range(STABLE_RUNS):
            again = sandbox.run_tests({**changed, path: tests}, path)
            if unstable := [t for t in r["fail_to_pass"] if again.get(t, [""])[0] != "passed"]:
                raise Rejected(f"tests are not stable: {unstable[:5]}")
        self.log(slot, events, f"feature tests passed {STABLE_RUNS} more times")
        requirement = author.polish(ask, requirement, tests)

        # An engineer who has seen neither the solution nor the tests tries the task. If that
        # exposes a gap in the requirement, the gap is closed and someone new tries again.
        blind = self.blind(ask, slot, requirement, tests, name, r["fail_to_pass"])
        self.log(slot, events, f"blind attempt: {blind['passed']}/{blind['total']} feature tests, "
                 f"{blind['broken']} existing tests broken", failed=sorted(blind["failed"]))
        if blind["failed"]:
            a = author.audit(ask, requirement, tests,
                             "\n\n".join(f"{k}\n{v}" for k, v in blind["failed"].items()))
            self.log(slot, events, f"audit after blind attempt: {len(a['gaps'])} gaps", gaps=a["gaps"])
            if a.get("requirement_changes"):
                requirement = author.revise_requirement(ask, requirement, a["requirement_changes"])
                blind = self.blind(ask, slot, requirement, tests, name, r["fail_to_pass"])
                self.log(slot, events, f"second blind attempt: {blind['passed']}/{blind['total']} "
                         f"feature tests, {blind['broken']} existing tests broken")
        return {"slug": idea["slug"], "title": idea["title"], "use_case": idea["use_case"],
                "new_names": idea["new_names"], "area": slot.area, "kind": idea["kind"],
                "request": self.requests[number], "instruction": requirement, "patch": src.patch(changed), "tests": tests,
                "test_file": name, "fail_to_pass": r["fail_to_pass"], "pass_to_pass": self.existing,
                "mutation": mutation, "blind": blind, "rival": rival}

    def settle(self, ask, slot, events, requirement, changed, tests, name, audited=False):
        """Correct whoever is wrong until requirement, solution and tests agree."""
        for round_ in range(1, MAX_ROUNDS + 2 * bool(slot.hard) + 1):
            if error := author.tests_error(tests):
                self.log(slot, events, f"round {round_}: {error}")
                tests = author.fix_tests(ask, requirement, tests, error)
                continue
            r = self.check(changed, tests, name)
            self.log(slot, events, f"round {round_}: {len(r['fail_to_pass'])} feature tests work, "
                     f"{len(r['failing'])} fail, {len(r['not_new'])} pass without the feature, "
                     f"{len(r['broken'])} existing tests break",
                     failing=sorted(r["failing"]), not_new=r["not_new"],
                     broken=sorted(r["broken"])[:20])
            if r["failing"] or r["broken"]:
                failing, broken = ("\n\n".join(f"{k}\n{v}" for k, v in list(r[x].items())[:8])
                                   for x in ("failing", "broken"))
                v = author.review(ask, requirement, self.src.patch(changed), tests, failing, broken)
                self.log(slot, events, "review: corrected " + (", ".join(
                    k.split("_")[0] for k, text in v.items() if text) or "nothing"), **v)
                if v.get("requirement_changes"):
                    requirement = author.revise_requirement(ask, requirement, v["requirement_changes"])
                if v.get("solution_problem"):
                    changed = self.fix(ask, slot, requirement, changed, v["solution_problem"], events)
                if v.get("tests_problem"):
                    tests = author.fix_tests(ask, requirement, tests, v["tests_problem"])
            elif r["not_new"]:
                tests = author.fix_tests(ask, requirement, tests, "These tests already pass without "
                                         "the feature. Rewrite them to depend on it, merge them into "
                                         "other tests, or remove them:\n" + "\n".join(r["not_new"]))
            elif not audited:
                audited = True
                a = author.audit(ask, requirement, tests)
                self.log(slot, events, f"audit: {len(a['gaps'])} unstated expectations", gaps=a["gaps"])
                if a.get("requirement_changes"):
                    requirement = author.revise_requirement(ask, requirement,
                                                            a["requirement_changes"])
                mutation = self.mutation(changed, tests, name)
                self.log(slot, events, f"mutation: {mutation['caught']}/{mutation['total']} caught")
                if mutation["survivors"]:
                    text = "\n".join(f"{m['path']}:{m['line']} {m['change']}: {m['code']}"
                                     for m in mutation["survivors"])
                    tests = author.fix_tests(ask, requirement, tests, "Keep the existing tests and add "
                                             "some that would catch these deliberately broken versions "
                                             "of the solution. Skip any that cannot change behaviour "
                                             "stated in the requirement:\n" + text)
                    continue
                break
            else:
                break
        else:
            raise Rejected(f"not settled after {round_} rounds")
        return requirement, changed, tests, r

    def sharpen(self, ask, slot, events, requirement, changed, tests, name, r, draft):
        """Let a small model work on the task. If it solves everything, find what the tests miss."""
        if slot.hard >= 2:
            return self.sharpen_until_caught(ask, slot, events, requirement, changed, tests, name, r, draft)
        path = f"{REPO.tests}/{name}"
        for k in range(1, MAX_RIVALS + 1):
            folder = self.out / "drafts" / f"{slot.index}-{Path(name).stem}"
            harbor.write_package(folder, {**draft, "instruction": requirement, "tests": tests,
                                          "patch": self.src.patch(changed), "fail_to_pass": r["fail_to_pass"]})

            def attempt():
                with self.rivals:
                    result = benchmark.attempt(folder, RIVAL, self.out / "harbor-jobs")
                if result["reward"] is None:
                    raise harbor.HarborFailed(f"the {RIVAL} attempt gave no reward")
                return {"model": RIVAL, "reward": result["reward"], "patch": result["patch"]}
            rival = ask.remember("rival", attempt)
            self.log(slot, events, f"{rival['model']} attempt {k}: reward {rival['reward']:.2f}")
            if rival["reward"] < 1:
                return requirement, changed, tests, r, rival["reward"]
            sharper = author.sharpen(ask, requirement, tests, rival["patch"])
            if not sharper:
                continue
            settled = self.settle(ask, slot, events, requirement, changed, sharper, name, audited=True)
            if len(settled[3]["fail_to_pass"]) < len(r["fail_to_pass"]):
                self.log(slot, events, "sharper tests dropped existing ones, so they were not used")
                continue
            requirement, changed, tests, r = settled
            a = author.audit(ask, requirement, tests)
            if a.get("requirement_changes"):
                requirement = author.revise_requirement(ask, requirement, a["requirement_changes"])
            new = sandbox.run_tests({**self.src.apply_patch(rival["patch"]), path: tests}, path)
            missed = [t for t in r["fail_to_pass"] if new.get(t, [""])[0] != "passed"]
            self.log(slot, events, f"sharper tests: {len(missed)} of {len(r['fail_to_pass'])} now catch it",
                     caught_by=missed)
            if missed:
                return requirement, changed, tests, r, 1 - len(missed) / len(r["fail_to_pass"])
        raise Rejected(f"too easy: {RIVAL} solved it every time")

    def sharpen_until_caught(self, ask, slot, events, requirement, changed, tests, name, r, draft):
        """Level 2: fresh attempts continue until the final tests catch two of them, the last included."""
        path = f"{REPO.tests}/{name}"
        attempts = []
        for k in range(1, MAX_FRESH + 1):
            folder = self.out / "drafts" / f"{slot.index}-{Path(name).stem}"
            harbor.write_package(folder, {**draft, "instruction": requirement, "tests": tests,
                                          "patch": self.src.patch(changed), "fail_to_pass": r["fail_to_pass"]})

            def attempt():
                with self.rivals:
                    result = benchmark.attempt(folder, RIVAL, self.out / "harbor-jobs")
                if result["reward"] is None:
                    raise harbor.HarborFailed(f"the {RIVAL} attempt gave no reward")
                return {"model": RIVAL, "reward": result["reward"], "patch": result["patch"]}
            rival = ask.remember("rival", attempt)
            attempts.append(rival)
            self.log(slot, events, f"{rival['model']} fresh attempt {k}: reward {rival['reward']:.2f}")
            caught = sum(self.fails(a["patch"], tests, path, r["fail_to_pass"]) for a in attempts)
            if rival["reward"] < 1 and caught >= 2:
                self.log(slot, events, f"final tests catch {caught} of {len(attempts)} attempts")
                return requirement, changed, tests, r, rival["reward"]
            if rival["reward"] < 1:
                continue
            sharper = author.sharpen(ask, requirement, tests, rival["patch"])
            if not sharper:
                continue
            settled = self.settle(ask, slot, events, requirement, changed, sharper, name, audited=True)
            if len(settled[3]["fail_to_pass"]) < len(r["fail_to_pass"]):
                self.log(slot, events, "sharper tests dropped existing ones, so they were not used")
                continue
            requirement, changed, tests, r = settled
            a = author.audit(ask, requirement, tests)
            if a.get("requirement_changes"):
                requirement = author.revise_requirement(ask, requirement, a["requirement_changes"])
        caught = sum(self.fails(a["patch"], tests, path, r["fail_to_pass"]) for a in attempts)
        if not caught:
            raise Rejected(f"too easy: {RIVAL} solved it {len(attempts)} times")
        self.log(slot, events, f"final tests catch {caught} of {len(attempts)} attempts")
        return requirement, changed, tests, r, attempts[-1]["reward"]

    def fails(self, patch, tests, path, fail_to_pass) -> bool:
        """Whether the current tests catch at least one mistake in an attempt."""
        if not patch.strip():
            return True
        try:
            files = self.src.apply_patch(patch)
        except RuntimeError:
            return True
        result = sandbox.run_tests({**files, path: tests}, path)
        return any(result.get(t, [""])[0] != "passed" for t in fail_to_pass)

    def fix(self, ask, slot, requirement, changed, problem, events):
        for _ in range(3):
            reply = author.fix_solution(ask, self.src, slot, requirement, changed, problem)
            try:
                return self.src.tidy(self.src.apply_edits(reply, changed))
            except EditError as e:
                self.log(slot, events, "correction did not apply", error=str(e)[:500])
                problem += f"\n\nYour last edits were not applied: {e}"
        raise Rejected("corrections never applied")

    def mutation(self, changed, tests, name):
        broken = mutate.sample(changed, lambda p: self.src.read(p) if p in self.src.files else "",
                               self.seed, REPO.mutants)
        path = f"{REPO.tests}/{name}"
        caught = sandbox.run_mutants({**changed, path: tests}, path, broken)
        broken = [m for m in broken if caught[m["id"]] != "invalid"]
        survivors = [{"path": m["path"], "line": m["line"], "change": m["change"],
                      "code": changed[m["path"]].splitlines()[m["line"] - 1].strip()}
                     for m in broken if not caught[m["id"]]]
        return {"total": len(broken), "caught": len(broken) - len(survivors), "survivors": survivors}

    def blind(self, ask, slot, requirement, tests, name, fail_to_pass):
        result = {"total": len(fail_to_pass), "passed": 0, "broken": 0, "failed": {}}
        try:
            changed = self.src.apply_edits(
                author.write_solution(ask, self.src, slot, requirement, step="blind-attempt"), {})
        except EditError as e:
            return {**result, "failed": {"edits did not apply": str(e)[:300]}}
        path = f"{REPO.tests}/{name}"
        new = sandbox.run_tests({**changed, path: tests}, path)
        old = sandbox.run_tests(changed, REPO.tests)
        result["failed"] = {t: new.get(t, ["", "not run"])[1] for t in fail_to_pass
                            if new.get(t, [""])[0] != "passed"}
        result["passed"] = len(fail_to_pass) - len(result["failed"])
        result["broken"] = sum(old.get(t, [""])[0] != "passed" for t in self.existing)
        return result

    # ---------------------------------------------------------------- whole run

    def slot(self, slot: Slot) -> dict:
        events: list[dict] = []
        record = {"slot": slot.index, "area": slot.area, "kind": slot.kind, "accepted": False,
                  "events": events}
        start = time.time()
        for k in range(1, MAX_PROPOSALS + 1):
            ask = Session(self.out / "recordings" / f"{slot.index}-{k}", self.replay)
            try:
                task = self.build(ask, slot, events)
                folder = self.out / "tasks" / f"{REPO.name}-{task['slug']}"
                harbor.write_package(folder, task)
                with self.lock:         # Harbor runs one at a time
                    runs = {a: harbor.run(folder, a, self.out / "harbor-jobs") for a in ("nop", "oracle")}
                rewards = {a: r["reward"] for a, r in runs.items()}
                self.log(slot, events, f"harbor rewards: {rewards}")
                if rewards != {"nop": 0.0, "oracle": 1.0}:
                    shutil.rmtree(folder)
                    raise Rejected(f"harbor rewards were {rewards}")
                record.update(accepted=True, task=folder.name, title=task["title"],
                              use_case=task["use_case"], new_names=task["new_names"], kind=task["kind"],
                              request=task["request"],
                              feature_tests=len(task["fail_to_pass"]),
                              regression_tests=len(task["pass_to_pass"]),
                              patch_lines=sum(line[:1] == "+" and line[:3] != "+++"
                                              for line in task["patch"].splitlines()),
                              mutation=task["mutation"], blind=task["blind"], harbor=runs,
                              rival=task["rival"],
                              proposals=k)
                break
            except (Rejected, author.FormatError, SyntaxError, sandbox.SandboxError) as e:
                self.log(slot, events, f"rejected: {e}")
            except (ModelUnavailable, sandbox.DockerUnavailable, harbor.HarborFailed) as e:
                self.log(slot, events, f"interrupted: {e}")     # says nothing about the idea
                record["interrupted"] = True
                break
            except Exception as e:      # noqa: BLE001 - one broken idea must not end the run
                self.log(slot, events, f"rejected: unexpected {type(e).__name__}: {e}",
                         traceback=traceback.format_exc()[-3000:])
        record["minutes"] = round((time.time() - start) / 60, 1)
        return record

    def run(self) -> dict:
        sandbox.build_image()
        runs = [sandbox.run_tests({}, REPO.tests) for _ in range(3)]
        failing = [t for t, v in runs[0].items() if all(r.get(t, ["failed"])[0] == "failed" for r in runs)]
        if failing:
            raise SystemExit(f"the base commit does not pass its own tests: {failing[:5]}")
        self.existing = sorted(t for t in runs[0] if all(r.get(t, [""])[0] == "passed" for r in runs))
        print(f"baseline: {len(self.existing)} existing tests pass in all 3 runs", flush=True)
        saved = self.out / "run.json"
        if self.replay:
            before = json.loads(saved.read_text())
            self.heads, self.hard = before["upstream_heads"], int(before.get("hard", 0))
        else:
            if self.out.exists() and not self.resume:
                shutil.rmtree(self.out)
            self.heads = self.src.upstream_heads()
        for part in ("tasks", "drafts", "harbor-jobs", "logs"):
            shutil.rmtree(self.out / part, ignore_errors=True)
        with ThreadPoolExecutor(self.n) as pool:
            records = list(pool.map(self.slot, variation_plan(self.n, self.seed, self.hard)))
        result = {
            "repository": REPO.url, "version": REPO.version, "base_commit": REPO.base_commit,
            "seed": self.seed, "hard": self.hard, "upstream_heads": self.heads,
            "existing_tests": len(self.existing), "tasks": records,
        }
        if self.replay:
            result.update({k: json.loads(saved.read_text())[k] for k in ("provider", "model")})
        else:
            result.update(provider=provider(), model=model())
        saved.write_text(json.dumps(result, indent=1) + "\n")
        return result
