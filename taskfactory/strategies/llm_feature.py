"""New-feature tasks written by an LLM (optional; needs an API key).

The deterministic strategies can only ask for code that already exists. This
strategy asks a model to invent a *new*, realistic feature for a module (for a
shop: "support discount codes that only apply to one category"), and to write
both the implementation and a pytest file for it. The pipeline then treats the
model's output like any other candidate: the feature must make its new tests
pass, the old suite must stay green, and the tests must fail without the
feature. Anything the model gets wrong is rejected by validation, not trusted."""

from __future__ import annotations

import ast
import random

from .. import llm
from ..tasks import Candidate

SYSTEM = ("You are a senior engineer writing realistic, self-contained tickets for a "
          "codebase. You respond with JSON only.")

PROMPT = """Here is a module from a Python project, followed by one existing test file
for style reference.

### {module_path}
```python
{module_src}
```

### {test_path} (style reference)
```python
{test_src}
```

Invent ONE realistic new feature or behaviour change for this module that a product
team might ask for (examples of the flavour: a new coupon rule, a new validation, an
extra option on an existing function). Requirements:
- It must be implementable by editing only {module_path}, in 10-60 lines.
- Keep every existing public function and its current behaviour working.
- Write 4-8 focused pytest tests for the new behaviour, importing from the package.
  Tests must be deterministic (no network, no time.now - pass dates explicitly).

Reply with a JSON object with keys:
"title": short ticket title,
"problem_statement": the ticket body in Markdown (requirements and acceptance
criteria, no implementation hints, no code of the solution),
"module_source": the complete new contents of {module_path},
"test_source": the complete contents of a new test file.
"""


class LLMFeature:
    name = "llm_feature"

    def __init__(self, index, sources, covmap, repo_root=None, per_module=1, test_dir="tests"):
        self.index = index
        self.sources = sources
        self.covmap = covmap
        self.repo_root = repo_root
        self.per_module = per_module
        self.test_dir = test_dir

    def _style_test(self, rel):
        stem = rel.rsplit("/", 1)[-1][:-3]
        tests = sorted((self.repo_root / self.test_dir).glob("test_*.py"))
        for t in tests:
            if stem in t.name:
                return t
        return tests[0] if tests else None

    def candidates(self, rng: random.Random):
        if not llm.available():
            return
        modules = sorted(self.index.by_module())
        rng.shuffle(modules)
        for rel in modules:
            src = self.sources[rel]
            style = self._style_test(rel)
            for k in range(self.per_module):
                try:
                    text = llm.complete(SYSTEM, PROMPT.format(
                        module_path=rel, module_src=src,
                        test_path=style.relative_to(self.repo_root).as_posix() if style else "",
                        test_src=style.read_text() if style else ""), temperature=0.7)
                    data = llm.extract_json(text)
                    new_src, test_src = data["module_source"], data["test_source"]
                    ast.parse(new_src)
                    ast.parse(test_src)
                except (llm.LLMUnavailable, KeyError, ValueError, SyntaxError) as e:
                    print(f"[llm_feature] {rel}: skipped ({type(e).__name__}: {str(e)[:120]})")
                    continue
                slug = "".join(c if c.isalnum() else "_" for c in data.get("title", "feature").lower())[:40]
                test_rel = f"{self.test_dir}/test_llm_{slug.strip('_')}_{k}.py"
                yield Candidate(
                    strategy=self.name, kind="llm", targets=[rel], module_path=rel,
                    broken={rel: src}, original={rel: new_src},
                    info={"title": data.get("title", "New feature"),
                          "statement": data.get("problem_statement", ""),
                          "new_tests": {test_rel: test_src}})
