"""Feature-implementation tasks.

Take working, tested functions and replace their bodies with a stub, keeping
signature and docstring. The solver must implement the feature from the
requirements; the original body is the reference solution and the tests that
exercise it become the hidden acceptance tests.

Single-function tasks are the common case. "Multi" tasks stub 2-3 related
functions in the same class or module, which reads like a small feature
ticket ("implement reservation handling in Inventory")."""

from __future__ import annotations

import random

from ..edits import stub_function
from ..tasks import Candidate


class FeatureRemoval:
    name = "feature_removal"

    def __init__(self, index, sources, covmap, min_body_lines=2, max_group=3):
        self.index = index
        self.sources = sources          # relpath -> text
        self.covmap = covmap
        self.min_body_lines = min_body_lines
        self.max_group = max_group

    def _eligible(self):
        from ..coverage_map import tests_for_lines
        out = []
        for f in self.index.functions:
            if f.body_start <= f.lineno or f.body_lines < self.min_body_lines:
                continue
            if f.qualname.split(".")[-1].startswith("__") and f.qualname.split(".")[-1] != "__init__":
                continue
            if not tests_for_lines(self.covmap, f.module_path, f.body_start, f.end_lineno):
                continue          # untested code cannot be validated
            out.append(f)
        return out

    def _make(self, funcs, kind):
        rel = funcs[0].module_path
        src = self.sources[rel]
        broken = src
        # stub bottom-up so earlier line numbers stay valid
        for f in sorted(funcs, key=lambda f: f.lineno, reverse=True):
            broken = stub_function(broken, f.body_start, f.end_lineno,
                                   f"TODO: implement {f.qualname}")
        return Candidate(
            strategy=self.name, kind=kind, targets=[f.id for f in funcs], module_path=rel,
            broken={rel: broken}, original={rel: src},
            info={"functions": [{"qualname": f.qualname, "signature": f.signature,
                                 "docstring": f.docstring, "is_method": f.is_method,
                                 "body_lines": f.body_lines, "complexity": f.complexity}
                                for f in funcs]})

    def candidates(self, rng: random.Random):
        funcs = self._eligible()
        for f in funcs:
            yield self._make([f], "single")
        # related groups: methods of the same class, or neighbouring functions
        groups: dict[tuple, list] = {}
        for f in funcs:
            owner = f.qualname.split(".")[0] if f.is_method else "<module>"
            groups.setdefault((f.module_path, owner), []).append(f)
        for (rel, owner), members in sorted(groups.items()):
            if len(members) < 2:
                continue
            members = sorted(members, key=lambda f: f.lineno)
            for size in range(2, min(self.max_group, len(members)) + 1):
                for start in range(0, len(members) - size + 1):
                    yield self._make(members[start:start + size], f"multi-{size}")
