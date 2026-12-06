"""Runs vitest or jsoncpp tests and turns the results into a reward. Standard library only.

    grade.py run OUT.json PATH   run one test file, or every existing test in a folder
    grade.py quick PATH          exit 0 if a test file passes, 1 if not, 97 if the code does not build
    grade.py grade               grade /app against fail_to_pass / pass_to_pass
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = Path("/logs/verifier")
WARNINGS = re.compile(r"\x1b\[[0-9;]*m")


def sh(command, timeout):
    try:
        p = subprocess.run(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        return -1, "timed out"
    return p.returncode, WARNINGS.sub("", p.stdout.decode(errors="replace"))


# The repository's own settings, without its type checker, which is slow and not about behaviour.
VITEST_CONFIG = """
const conditions = ["@zod/source", "default"];
const resolve = { conditions, externalConditions: conditions };
export default { root: "/app", resolve, ssr: { resolve }, test: { watch: false, silent: true,
  testTimeout: 60000, setupFiles: ["/app/scripts/fail-on-console.ts"] } };
"""


def vitest(path, timeout):
    Path("/tmp/vitest.config.mjs").write_text(VITEST_CONFIG)
    out = Path("/tmp/vitest.json")
    out.unlink(missing_ok=True)
    _, log = sh("npx vitest run --config /tmp/vitest.config.mjs --maxWorkers=2 "
                f"--reporter=json --outputFile={out} {path}", timeout)
    results = {}
    if not out.exists():
        return {f"{path}::(does not run)": ["failed", log[-1500:]]}
    for suite in json.loads(out.read_text())["testResults"]:
        name = str(Path(suite["name"]).relative_to("/app"))
        if not suite["assertionResults"]:
            results[f"{name}::(does not run)"] = ["failed", suite["message"][:1500]]
        for test in suite["assertionResults"]:
            key = f"{name}::{test['fullName']}"
            state = {"passed": "passed", "failed": "failed"}.get(test["status"], "skipped")
            if results.get(key, [""])[0] != "failed":
                results[key] = [state, "\n".join(test["failureMessages"])[:1500]]
    return results


def jsoncpp(path, timeout):
    single = path.endswith(".cpp")
    target = "jsoncpp_static" if single else "jsoncpp_test"
    code, log = sh(f"cmake --build /build -j2 --target {target}", timeout)
    if code == 0 and single:
        code, log = sh(f"g++ -std=c++11 -Iinclude -Isrc/test_lib_json {path} src/test_lib_json/jsontest.cpp "
                       "$(find /build -name 'libjsoncpp*.a' | head -1) -o /tmp/feature", timeout)
    if code:
        errors = [line for line in log.splitlines() if "error" in line or "undefined reference" in line]
        return {f"{path}::(does not build)": ["failed", "\n".join(errors or [log])[:1500]]}
    program = "/tmp/feature" if single else "$(find /build -name jsoncpp_test -type f | head -1)"
    _, log = sh(program, timeout)
    results = {}
    for name, state in re.findall(r"^Testing (\S+): (OK|FAILED)", log, re.M):
        details = log[log.rfind(name):][:1500] if state == "FAILED" else ""
        results[f"{path}::{name}"] = ["passed" if state == "OK" else "failed", details]
    return results or {f"{path}::(crashed)": ["failed", log[-1500:]]}


def collect(path, timeout):
    return (jsoncpp if Path("/build").exists() else vitest)(path, timeout)


def grade():
    feature = json.loads((HERE / "fail_to_pass.json").read_text())
    existing = json.loads((HERE / "pass_to_pass.json").read_text())
    new = collect(feature[0].split("::")[0], 600)
    old = {}
    for folder in sorted({str(Path(t.split("::")[0])) if t.split("::")[0].endswith("test_lib_json")
                          else str(Path(t.split("::")[0]).parent) for t in existing}):
        old.update(collect(folder, 900))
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
        Path(sys.argv[2]).write_text(json.dumps(collect(sys.argv[3], 900)))
    elif sys.argv[1] == "quick":
        found = collect(sys.argv[2], 120)
        if any("(does not build)" in name for name in found):
            sys.exit(97)
        sys.exit(any(state == "failed" for state, _ in found.values()))
    else:
        grade()
