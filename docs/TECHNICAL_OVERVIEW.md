# Coding Task Factory — technical overview

## Problem

Build a reusable system that creates realistic software-development tasks from an
existing codebase, each with requirements, a working reference solution and
automated tests, and show that the tasks are different, reliable and repeatable.

## Approach in one paragraph

The factory mines tasks from code that already works and is already tested. It
indexes every function with Python's AST, records which test executes which line
(coverage.py dynamic contexts), and asks pluggable *strategies* to propose
candidate tasks: stub out a feature for the solver to implement, or inject one
realistic bug for the solver to fix. Each candidate runs the target's full test
suite in a throw-away sandbox; only candidates where specific tests fail before and
pass after survive. The factory then writes the task as three patches, hides the
tests that would give the answer away, rebuilds the task from those patch files
alone and re-runs everything three times. A task is accepted only if it passes
the whole contract every time.

## Pipeline

1. **Index** (`repo.py`). Functions and methods with exact line spans, docstring,
   signature and cyclomatic complexity. Trivial bodies and test files are skipped.
2. **Coverage map** (`coverage_map.py`). One instrumented test run gives, for each
   source line, the tests that execute it. Strategies use it to target only code
   that some test exercises, so almost every candidate is checkable. Cached per
   content hash.
3. **Strategies** (`strategies/`).
   - *feature_removal*: replace the body of 1–3 related functions (same class or
     module) with `raise NotImplementedError`, keeping signature and docstring.
   - *bug_injection*: one-token mutation on a covered line, from seven bug
     families seen in real defects (boundary `<`/`<=`, inverted comparison,
     arithmetic operator, off-by-one constant, `and`/`or`, dropped `not`,
     `min`/`max`). Edits are surgical (column-exact), so diffs stay one line.
   - *llm_feature* (optional): an LLM invents a new feature plus its tests; it is
     accepted only if validation proves it.
4. **Sampling** (`pipeline.py`). Candidates are deduplicated by a hash of their
   normalised diff, then ordered with a seeded, stratified round-robin over
   strategy × module × bug family, with a cap per function. This is what makes the
   output varied, and, because nothing depends on timing, reproducible.
5. **Screening** (`validate.py`). Full suite on the "before" state, in parallel.
   FAIL_TO_PASS = fails before and passes on the working code; PASS_TO_PASS =
   passes on both. Rejected: nothing fails (equivalent mutant or untested
   behaviour), collection breaks, too many tests fail (blast radius > 35 %), or
   tests disappear.
6. **Statements** (`statements.py`). Feature tickets list the signature, the
   documented contract and acceptance criteria derived from the hidden test names.
   Bug reports carry a reproduction (one failing test), the actual error, and the
   expected result. They come in three disclosure levels: function named, module
   named, or symptom only. Statements never contain the solution or line numbers,
   and a test asserts this.
7. **Patches and verification**. `setup.patch` (base → solver view, with answer
   tests hidden), `gold.patch` (reference solution), `test.patch` (restores hidden
   tests). Verification uses only these files and `git apply`, as an external
   grader would. It checks four things: the solver's visible suite is green, every
   FAIL_TO_PASS fails once tests are restored, the gold patch makes every
   FAIL_TO_PASS pass with no PASS_TO_PASS lost, and all repetitions agree.
8. **Export**. SWE-bench-compatible `tasks.jsonl`, one folder per task, and a
   generation log with the rejection funnel and a SHA-256 of the task file.

## Evidence

- **Reliable**: every accepted task passed its contract three times from
  patch files alone. The oracle solver (gold patch) resolves 100 %, and the null
  solver (no change) resolves 0 %, on both targets.
- **Repeatable**: the same seed run twice produces a byte-identical `tasks.jsonl`
  (same SHA-256). Run-specific noise such as memory addresses and temp paths is
  stripped from statements.
- **Different**: different seeds produce mostly different task sets (low
  Jaccard overlap). Each run spreads over all modules, many distinct functions,
  both strategies, seven bug families, three disclosure levels and three
  difficulty tiers.
- **General**: the same code runs unchanged on two unrelated codebases
  (e-commerce and expense-splitting), and on any pytest project via `--repo`.
- **Bonus**: injected bugs that no test catches are reported as concrete gaps
  in the target's test suite.

## Difficulty calibration

The score combines the number of functions to implement, the size and complexity
of the reference solution, the number of hidden tests, the bug report's
disclosure level and the bug family. The score is bucketed into easy, medium and
hard. The LLM solver (`--solver llm`) gives an empirical check: resolve rates
should fall from easy to hard.

## Design choices and trade-offs

- **Mining existing code rather than generating it** gives correct reference
  solutions and human-written tests for free. The limitation is that these tasks
  ask for code that once existed, so the LLM strategy is there for genuinely new
  features.
- **Hiding tests, SWE-bench style** stops a solver from reading the answer from the
  test file, while keeping the solver's visible suite green.
- **The standard library only**, plus pytest and coverage, keeps the factory easy
  to drop into any CI or container.
- **Sandboxing**: every run uses a temporary copy plus timeouts. For untrusted
  repositories, run the provided Docker image.
