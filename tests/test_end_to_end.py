"""Generate a few tasks from the bundled ShopKart target and check the
SWE-bench-style contract end to end."""

import json
from pathlib import Path

import pytest

from taskfactory.evaluate import evaluate
from taskfactory.pipeline import generate, load_target

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    out = tmp_path_factory.mktemp("run")
    target = load_target(ROOT / "targets" / "shopkart", ["shopkart"], ["tests"])
    tasks, glog = generate(target, out, n=4, seed=3, repeats=1, workers=2,
                           cache_dir=out / "cache")
    return target, out, tasks, glog


def test_tasks_produced(run):
    _, out, tasks, glog = run
    assert len(tasks) == 4
    assert {t.strategy for t in tasks} == {"feature_removal", "bug_injection"}
    for t in tasks:
        assert t.FAIL_TO_PASS and t.PASS_TO_PASS
        assert t.validation["visible_suite_green"] and t.validation["stable"]
        d = out / "tasks" / t.instance_id
        assert (d / "problem.md").exists() and (d / "gold.patch").exists()
        # statements never leak the reference code
        added = [l[1:].strip() for l in t.gold_patch.splitlines()
                 if l.startswith("+") and not l.startswith("+++") and len(l.strip()) > 12]
        assert not any(a in t.problem_statement for a in added)


def test_oracle_and_null(run):
    target, out, _, _ = run
    assert evaluate(target, out / "tasks.jsonl", "oracle")["summary"]["resolve_rate"] == 1.0
    assert evaluate(target, out / "tasks.jsonl", "null")["summary"]["resolve_rate"] == 0.0


def test_same_seed_same_tasks(run, tmp_path):
    target, out, _, glog = run
    _, glog2 = generate(target, tmp_path, n=4, seed=3, repeats=1, workers=2,
                        cache_dir=out / "cache")
    assert glog2["tasks_sha256"] == glog["tasks_sha256"]
    assert json.loads((tmp_path / "generation_log.json").read_text())["produced"] == 4
