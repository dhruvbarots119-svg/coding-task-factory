"""Runs tests and turns the results into a reward. Standard library and pytest only.

    grade.py run OUT.json ARGS...   run pytest, write {test id: [outcome, message]}
    grade.py grade                  grade /app against fail_to_pass / pass_to_pass
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = Path("/logs/verifier")


class Collector:
    def __init__(self):
        self.results = {}

    def pytest_runtest_logreport(self, report):
        previous = self.results.get(report.nodeid, [None, ""])
        if previous[0] == "failed":
            return
        if report.failed:
            self.results[report.nodeid] = ["failed", report.longreprtext[-1500:]]
        elif report.skipped:
            self.results[report.nodeid] = ["skipped", ""]
        elif report.when == "call":
            self.results[report.nodeid] = ["passed", ""]

    def pytest_collectreport(self, report):
        if report.failed:
            self.results[report.nodeid + "::(collection)"] = ["failed", report.longreprtext[-1500:]]


def run(out, args):
    import pytest

    collector = Collector()
    pytest.main(["-q", "--no-header", "-p", "no:cacheprovider", *args], plugins=[collector])
    Path(out).write_text(json.dumps(collector.results))


def collect(args, timeout):
    """Run pytest in its own process, so a crash or hang only means 'no results'."""
    out = Path("/tmp/results.json")
    out.unlink(missing_ok=True)
    try:
        subprocess.run([sys.executable, __file__, "run", str(out), *args], timeout=timeout)
    except subprocess.TimeoutExpired:
        print("tests timed out")
    return json.loads(out.read_text()) if out.exists() else {}


def grade():
    feature = json.loads((HERE / "fail_to_pass.json").read_text())
    existing = json.loads((HERE / "pass_to_pass.json").read_text())
    new = collect([feature[0].split("::")[0]], 300)
    old = collect(["tests", "--ignore", feature[0].split("::")[0]], 600)
    passed = [t for t in feature if new.get(t, [""])[0] == "passed"]
    broken = [t for t in existing if old.get(t, [""])[0] != "passed"]
    reward = 0.0 if broken else len(passed) / len(feature)
    details = {
        "reward": reward,
        "feature_tests": {"passed": len(passed), "total": len(feature),
                          "failed": sorted(set(feature) - set(passed))},
        "regression_tests": {"passed": len(existing) - len(broken), "total": len(existing),
                             "failed": broken[:50]},
    }
    (LOGS / "details.json").write_text(json.dumps(details, indent=2))
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    print(json.dumps(details, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3:])
    else:
        grade()
