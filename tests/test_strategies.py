import ast
import random
from pathlib import Path

from taskfactory.repo import index_repo
from taskfactory.statements import criteria, humanize_test
from taskfactory.strategies.bug_injection import BugInjection
from taskfactory.strategies.feature_removal import FeatureRemoval
from taskfactory.pipeline import stratified_order

MOD = '''def clamp(x, lo, hi):
    """Clamp x to [lo, hi]."""
    if x < lo:
        return lo
    if x > hi and not lo > hi:
        return hi
    return max(x, lo) + 0


def total(items):
    s = 0
    for i in items:
        s = s + i * 2
    return s
'''


def _fixture(tmp_path: Path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "m.py").write_text(MOD)
    idx = index_repo(tmp_path, ["pkg"])
    # pretend every line is covered by one test
    covmap = {"lines": {"pkg/m.py": {str(i): ["tests/test_m.py::test_x"]
                                     for i in range(1, 30)}}, "tests": []}
    return idx, {"pkg/m.py": MOD}, covmap


def test_bug_injection_operators(tmp_path):
    idx, sources, covmap = _fixture(tmp_path)
    cands = list(BugInjection(idx, sources, covmap).candidates(random.Random(0)))
    kinds = {c.kind for c in cands}
    assert "boundary:<-><=" in kinds and "boundary:>->>=" in kinds
    assert "logic:and->or" in kinds and "not:drop" in kinds
    assert "minmax:max->min" in kinds and "arith:+->-" in kinds and "arith:*->//" in kinds
    assert "const:0->1" in kinds
    for c in cands:
        new = c.broken["pkg/m.py"]
        ast.parse(new)
        changed = [(a, b) for a, b in zip(MOD.splitlines(), new.splitlines()) if a != b]
        assert len(changed) == 1, c.kind            # exactly one line touched


def test_bug_injection_respects_coverage(tmp_path):
    idx, sources, _ = _fixture(tmp_path)
    covmap = {"lines": {"pkg/m.py": {"3": ["t::x"]}}, "tests": []}
    cands = list(BugInjection(idx, sources, covmap).candidates(random.Random(0)))
    assert cands and all(c.info["line"] == 3 for c in cands)


def test_feature_removal_single_and_multi(tmp_path):
    idx, sources, covmap = _fixture(tmp_path)
    cands = list(FeatureRemoval(idx, sources, covmap).candidates(random.Random(0)))
    kinds = sorted(c.kind for c in cands)
    assert kinds == ["multi-2", "single", "single"]
    single = [c for c in cands if c.targets == ["pkg/m.py::clamp"]][0]
    assert 'raise NotImplementedError("TODO: implement clamp")' in single.broken["pkg/m.py"]
    assert '"""Clamp x to [lo, hi]."""' in single.broken["pkg/m.py"]


def test_candidate_keys_unique(tmp_path):
    idx, sources, covmap = _fixture(tmp_path)
    cands = list(BugInjection(idx, sources, covmap).candidates(random.Random(0)))
    assert len({c.key for c in cands}) == len(cands)


def test_stratified_order_is_deterministic(tmp_path):
    idx, sources, covmap = _fixture(tmp_path)
    cands = list(BugInjection(idx, sources, covmap).candidates(random.Random(0)))
    cands += list(FeatureRemoval(idx, sources, covmap).candidates(random.Random(0)))
    mix = {"bug_injection": 0.5, "feature_removal": 0.5}
    a = [c.key for c in stratified_order(list(cands), random.Random(7), mix)]
    b = [c.key for c in stratified_order(list(cands), random.Random(7), mix)]
    c = [c.key for c in stratified_order(list(cands), random.Random(8), mix)]
    assert a == b and a != c and sorted(a) == sorted(c)


def test_humanize():
    assert humanize_test("tests/t.py::TestCouponValidity::test_valid_on_expiry_day") == \
        "coupon validity: valid on expiry day"
    assert humanize_test("tests/t.py::test_rates[books-0]") == "rates (books-0)"
    assert criteria(["a.py::test_x[1]", "a.py::test_x[2]"]) == ["x"]
