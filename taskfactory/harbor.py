"""Writes Harbor task packages and grades them with the real Harbor command."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .config import REPO
from .sandbox import ASSETS, check_space, dockerfile


def _toml(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def write_package(folder: Path, task: dict) -> None:
    """The five parts Harbor and the rules ask for, and nothing else."""
    if folder.exists():
        shutil.rmtree(folder)
    for sub in ("solution", "tests", "environment"):
        (folder / sub).mkdir(parents=True)

    def asset(name: str) -> str:
        text = (ASSETS / name).read_text()
        for key, value in (("base_commit", REPO.base_commit), ("tests", REPO.tests),
                           ("test_file", task["test_file"]), ("restore", REPO.restore)):
            text = text.replace("{" + key + "}", value)
        return text

    (folder / "instruction.md").write_text(task["instruction"])
    (folder / "environment/Dockerfile").write_text(dockerfile())
    (folder / "solution/solution.patch").write_text(task["patch"])
    (folder / "solution/solve.sh").write_text(asset("solve.sh"))
    (folder / "tests/test.sh").write_text(asset(REPO.test_script))
    (folder / "tests/grade.py").write_text((ASSETS / REPO.grader).read_text())
    (folder / "tests" / task["test_file"]).write_text(task["tests"])
    (folder / "tests/fail_to_pass.json").write_text(json.dumps(task["fail_to_pass"], indent=1) + "\n")
    (folder / "tests/pass_to_pass.json").write_text(json.dumps(task["pass_to_pass"], indent=1) + "\n")
    for script in ("solution/solve.sh", "tests/test.sh"):
        (folder / script).chmod(0o755)
    (folder / "task.toml").write_text(f"""schema_version = "1.4"

[task]
name = {_toml(f"taskfactory/{folder.name}")}
version = "1.0.0"
description = {_toml(task["title"])}
keywords = ["{REPO.language}", "{REPO.name}", "feature-development"]

[metadata]
repository = {_toml(REPO.url.removesuffix(".git"))}
repository_version = {_toml(REPO.version)}
base_commit = {_toml(REPO.base_commit)}
license = {_toml(REPO.license)}
language = "{REPO.language}"
task_type = "feature-development"
area = {_toml(task["area"])}
kind = {_toml(task["kind"])}
requested_in = {_toml(task["request"]["url"])}

[environment]
build_timeout_sec = 900.0
cpus = 1
memory_mb = 2048

[agent]
timeout_sec = 1800.0

[verifier]
timeout_sec = 900.0
""")


def rewards_in(out: Path) -> dict:
    """The reward and details a Harbor run left in `out`; the reward is None if there is none."""
    reward, details = None, {}
    for f in out.rglob("reward.txt"):
        reward = float(f.read_text())
    for f in out.rglob("details.json"):
        details = json.loads(f.read_text())
    return {"reward": reward, "details": details}


class HarborFailed(RuntimeError):
    """Harbor gave no reward, which means its environment crashed, not that the task is bad."""


def run(folder: Path, agent: str, jobs: Path) -> dict:
    """Grade with Harbor, allowing one environment crash."""
    for _ in range(2):
        result = run_once(folder, agent, jobs)
        if result["reward"] is not None:
            return result
    raise HarborFailed(f"no reward for {folder.name} with {agent}; see "
                       f"{jobs / f'{folder.name}-{agent}' / 'harbor.log'}")


def run_once(folder: Path, agent: str, jobs: Path) -> dict:
    """`harbor run` with the options the rules give. Returns the reward and the details."""
    check_space()
    out = jobs / f"{folder.name}-{agent}"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    command = ["harbor", "run", "-p", str(folder), "-a", agent, "-k", "1", "-o", str(out),
               "--no-delete", "-y"]
    p = subprocess.run(command, capture_output=True, text=True)
    (out / "harbor.log").write_text(p.stdout + p.stderr)
    for f in out.rglob("details.json"):
        logs = jobs.parent / "logs" / folder.name / agent
        logs.mkdir(parents=True, exist_ok=True)
        for name in ("details.json", "test-stdout.txt", "reward.txt"):
            shutil.copy(f.parent / name, logs / name)
    return {"agent": agent, **rewards_in(out)}
