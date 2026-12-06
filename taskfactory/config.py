"""What the factory works on: the repository, its starting commit and the variation plan.

The repository is chosen with --repo (or TF_REPO). The submission uses click; zod and jsoncpp show
that the same pipeline works for other languages.
"""

from __future__ import annotations

import os
import random
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RepoSpec:
    name: str
    url: str
    version: str
    base_commit: str
    license: str
    language: str
    src: str                            # where most of the code lives
    tests: str                          # what to run for the existing tests, and where new ones go
    areas: dict[str, list[str]]         # part of the library -> files its authors need to see
    test_rules: str                     # how a feature test file has to look
    edit: tuple[str, ...] = ()          # folders a solution may change (default: src)
    test_name: str = "test_{}.py"
    shown: tuple[str, ...] = ()         # files every author sees
    dockerfile: str = "Dockerfile"
    grader: str = "grade.py"
    test_script: str = "test.sh"
    restore: str = ""                   # paths the grader restores before testing
    changelog: str = ""
    docs: tuple[str, ...] = ()
    compatibility: str = ""             # what existing tests are strict about
    example_note: str = ""              # how example output has to look
    hard_parts: str = ""                # areas a hard task should combine
    mutants: int = 40
    not_features: frozenset[str] = field(default_factory=lambda: frozenset({"docs", "typing", "tests"}))

    @property
    def edit_roots(self) -> tuple[str, ...]:
        return self.edit or (self.src,)


CLICK = RepoSpec(
    name="click",
    url="https://github.com/pallets/click.git",
    version="8.5.1",
    base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
    license="BSD-3-Clause",
    language="python",
    src="src/click",
    tests="tests",
    shown=("src/click/__init__.py",),
    changelog="CHANGES.md",
    docs=("docs/", "examples/"),
    compatibility="click's existing tests compare the output of\n  `to_info_dict`, help pages and messages exactly, so unused features must leave them identical",
    example_note="An error is shown as the usage line, the\n  \"Try '... --help' for help.\" line, an empty line, and then the line starting with \"Error:\".",
    hard_parts="parsing, conversion, defaults, prompts, callbacks, help,\ncompletion, nested and chained commands, testing helpers",
    test_rules="""- One pytest file. Test through click's public API (usually click.testing.CliRunner), never
  through private helpers, and never assert anything the requirement does not state.
- Import only `click`, its public modules and the standard library at the top of the file. Reach
  new names through attributes (`click.new_name`) inside the tests.
- Cover each numbered requirement, the error cases with their exact messages, and at least
  three interactions with existing click features.""",
    areas={
    "option declarations and parameter processing": ["core.py", "decorators.py"],
    "parameter types and value conversion": ["types.py", "core.py"],
    "help and usage output": ["formatting.py", "core.py"],
    "terminal output and prompts": ["termui.py", "_termui_impl.py"],
    "the CliRunner testing helpers": ["testing.py", "core.py"],
    "shell completion": ["shell_completion.py", "core.py"],
    "command groups and command lookup": ["core.py", "decorators.py"],
    "usage errors and error reporting": ["exceptions.py", "core.py"],
    "context, defaults and environment variables": ["core.py", "globals.py"],
},
)

ZOD = RepoSpec(
    name="zod",
    url="https://github.com/colinhacks/zod.git",
    version="4.5.4",
    base_commit="e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653",
    license="MIT",
    language="typescript",
    src="packages/zod/src/v4",
    tests="packages/zod/src/v4/classic/tests",
    test_name="{}.feature.test.ts",
    shown=("packages/zod/src/v4/classic/external.ts",),
    dockerfile="Dockerfile.zod",
    grader="grade_multi.py",
    test_script="test_multi.sh",
    restore="packages/zod/src/v4/classic/tests packages/zod/src/v4/core/tests package.json vitest.config.ts packages/zod/vitest.config.ts scripts",
    docs=("packages/docs/content/",),
    compatibility="the existing tests compare error\n  messages, issue objects and JSON Schema output exactly, so unused features must leave them identical",
    example_note="Show results as code comments.",
    hard_parts="parsing, checks, transforms, codecs, defaults, error maps,\nobjects and unions, JSON Schema, async parsing, metadata",
    test_rules="""- One vitest file that starts with: import { expect, test } from "vitest"; import * as z from "zod/v4";
- Call new functions as `z.newName` or as schema methods inside the tests, with `as any` where the types do
  not know them yet. Test runtime behaviour only: no type-level assertions, no snapshots.
- Never use private helpers, and never assert anything the requirement does not state.
- Give every test a different name. No console output, which makes a test fail.
- Cover each numbered requirement, the error cases with their exact messages, and at least
  three interactions with existing zod features.""",
    areas={
        "objects, records and key handling": ["classic/schemas.ts", "core/schemas.ts", "core/api.ts"],
        "error messages and issue formatting": ["core/errors.ts", "classic/errors.ts", "core/checks.ts", "core/util.ts"],
        "string and number checks": ["core/checks.ts", "core/api.ts", "classic/schemas.ts", "classic/checks.ts"],
        "conversion to JSON Schema": ["core/to-json-schema.ts", "core/json-schema-processors.ts", "core/registries.ts"],
        "parsing functions and codecs": ["core/parse.ts", "classic/parse.ts", "classic/schemas.ts", "core/core.ts"],
    },
)

JSONCPP = RepoSpec(
    name="jsoncpp",
    url="https://github.com/open-source-parsers/jsoncpp.git",
    version="1.9.8",
    base_commit="8519b8381f3c741ad1421f88237b1deda0b11412",
    license="MIT",
    language="cpp",
    src="src/lib_json",
    edit=("src/lib_json", "include/json"),
    tests="src/test_lib_json",
    test_name="feature_{}.cpp",
    dockerfile="Dockerfile.jsoncpp",
    grader="grade_multi.py",
    test_script="test_multi.sh",
    restore="src/test_lib_json test CMakeLists.txt src/CMakeLists.txt",
    docs=("README.md", "example/"),
    compatibility="the existing tests compare written\n  JSON and error messages exactly, so unused features must leave them identical",
    example_note="Show results as code comments.",
    hard_parts="reading, writing, value access, iteration, comments,\nnumber handling, error reporting, reader and writer settings",
    mutants=12,
    not_features=frozenset({"docs", "build", "bug", "question"}),
    test_rules="""- One C++11 file in exactly this shape, with your own includes, helpers and tests:
    #include "jsontest.h"
    #include <deque>
    #include <json/json.h>
    static std::deque<JsonTest::TestCaseFactory> local_;
    #define FEATURE_TEST(name) JSONTEST_FIXTURE_V2(FeatureTest, name, local_)
    struct FeatureTest : JsonTest::TestCase {};
    FEATURE_TEST(someBehaviour) { JSONTEST_ASSERT_EQUAL(1, 1); }
    int main(int argc, const char* argv[]) {
      JsonTest::Runner runner;
      for (auto& test : local_) runner.add(test);
      return runner.runCommandLine(argc, argv);
    }
- Use JSONTEST_ASSERT, JSONTEST_ASSERT_EQUAL, JSONTEST_ASSERT_STRING_EQUAL and JSONTEST_ASSERT_THROWS.
- Never use private helpers, and never assert anything the requirement does not state.
- Cover each numbered requirement, the error cases with their exact messages, and at least
  three interactions with existing jsoncpp features.""",
    areas={
        "reading and parser settings": ["json_reader.cpp", "/include/json/reader.h", "/include/json/json_features.h"],
        "writing and output settings": ["json_writer.cpp", "/include/json/writer.h"],
        "values, lookup and paths": ["json_value.cpp", "/include/json/value.h"],
        "error reporting and source locations": ["json_reader.cpp", "json_value.cpp", "/include/json/reader.h", "/include/json/value.h"],
        "member order, comparison and iteration": ["json_value.cpp", "json_valueiterator.inl", "/include/json/value.h"],
    },
)

REPOS = {r.name: r for r in (CLICK, ZOD, JSONCPP)}
REPO = REPOS[os.environ.get("TF_REPO", "click")]
AREAS = REPO.areas


def path_of(file: str) -> str:
    """Repository path of a file named in `areas`: relative to src, or from the top if it starts with /."""
    return file[1:] if file.startswith("/") else f"{REPO.src}/{file}"


KINDS = [
    "a new rule that relates several values or parameters to each other",
    "a behaviour that changes how two existing features interact",
    "a new way to present or export information click already has",
    "a new reusable public class or function with several modes",
    "an opt-in change to an existing lookup, ordering or fallback behaviour",
    "a lifecycle or state-tracking feature with well-defined ordering",
]


@dataclass(frozen=True)
class Slot:
    """One cell of the variation plan."""
    index: int
    area: str
    kind: str
    files: tuple[str, ...]
    hard: int = 0                       # 0 normal, 1 hard, 2 harder


def variation_plan(n: int, seed: int, hard: int = 0) -> list[Slot]:
    """Pick `n` slots with no repeated area and no repeated kind (while they last)."""
    if n > len(AREAS):
        raise ValueError(f"at most {len(AREAS)} tasks per run, one per area")
    rng = random.Random(seed)
    areas, kinds = list(AREAS), list(KINDS)
    rng.shuffle(areas)
    rng.shuffle(kinds)
    return [Slot(i + 1, a, kinds[i % len(kinds)], tuple(path_of(f) for f in AREAS[a]), hard)
            for i, a in enumerate(areas[:n])]
