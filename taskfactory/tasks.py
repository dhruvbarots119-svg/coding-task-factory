"""Task data model.

A *candidate* is what a strategy proposes: a set of code edits that turn the
working codebase into a "before" state, plus metadata for the statement.
A *task* is a candidate that survived validation, with everything a solver or
grader needs:

    base repo @ base_commit
      + setup.patch   -> the state the solver sees (feature missing / bug in,
                         and the tests that would give the answer away hidden)
      + <solver patch>
      + test.patch    -> hidden tests restored
      -> run FAIL_TO_PASS + PASS_TO_PASS

gold.patch is the reference solution: applied in place of the solver patch it
must make every FAIL_TO_PASS test pass without breaking PASS_TO_PASS."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field


@dataclass
class Candidate:
    strategy: str                       # feature_removal | bug_injection | llm_feature
    kind: str                           # operator / sub-type, e.g. "compare:<=-><"
    targets: list[str]                  # function ids touched
    module_path: str
    broken: dict[str, str]              # relpath -> source of the "before" state
    original: dict[str, str]            # relpath -> source of the working state
    info: dict = field(default_factory=dict)   # strategy-specific facts for statements

    @property
    def key(self) -> str:
        from .edits import multi_diff, normalize_for_hash
        from .repo import stable_hash
        return stable_hash(self.strategy, normalize_for_hash(multi_diff(self.original, self.broken)))


@dataclass
class Task:
    instance_id: str
    repo: str
    base_commit: str
    strategy: str
    kind: str
    targets: list[str]
    module_path: str
    title: str
    problem_statement: str
    setup_patch: str
    gold_patch: str
    test_patch: str
    FAIL_TO_PASS: list[str]
    PASS_TO_PASS: list[str]
    hidden_tests: list[str]
    difficulty: str
    difficulty_score: float
    metrics: dict = field(default_factory=dict)
    validation: dict = field(default_factory=dict)
    seed: int = 0

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        return cls(**d)
