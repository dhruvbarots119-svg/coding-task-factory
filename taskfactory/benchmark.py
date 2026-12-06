"""Scores AI models on the generated tasks, through Harbor, to show what the tasks measure."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .harbor import rewards_in
from .sandbox import check_space

AGENT = "taskfactory.agent:ShellAgent"


def attempt(task: Path, model: str, jobs: Path) -> dict:
    check_space()
    out = jobs / f"{task.name}-{model}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)}
    p = subprocess.run(["harbor", "run", "-p", str(task), "-a", AGENT, "-m", model, "-k", "1",
                        "-o", str(out), "-y"], capture_output=True, text=True, env=env)
    (out / "harbor.log").write_text(p.stdout + p.stderr)
    patch = next((f.read_text() for f in out.rglob("final.patch")), "")
    return {**rewards_in(out), "patch": patch}


def run(out: Path, models: list[str]) -> dict:
    """Grade every model on every task once. Finished attempts are kept, so it can continue."""
    saved = out / "benchmark.json"
    scores = json.loads(saved.read_text()) if saved.exists() else {}
    for model in models:
        for task in sorted((out / "tasks").iterdir()):
            if scores.get(model, {}).get(task.name) is not None:
                continue
            result = attempt(task, model, out / "harbor-jobs")
            if result["reward"] is None:
                print(f"{model}: {task.name}: no result, see harbor.log", flush=True)
                continue
            d = result["details"]
            scores.setdefault(model, {})[task.name] = {
                "reward": result["reward"], "feature_tests": d["feature_tests"]["passed"],
                "of": d["feature_tests"]["total"], "broken_existing": len(d["regression_tests"]["failed"])}
            saved.write_text(json.dumps(scores, indent=1) + "\n")
            print(f"{model}: {task.name}: {result['reward']:.2f}", flush=True)
    return scores
