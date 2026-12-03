# Coding Task Factory

**A reusable system that turns any tested Python codebase into realistic, validated
software-development tasks — each with a written requirement, a working reference
solution and automated tests that prove it.**

Submission for the Innodata AI Hackathon, *Coding Task Factory* track.

```
                    ┌───────────────────────────── generation ──────────────────────────────┐
 existing repo ──►  index (AST)  ─►  per-test coverage map  ─►  strategies propose candidates
 + its test suite                                                 • feature implementation
                                                                  • bug fix (realistic mutation)
                                                                  • new feature (LLM, optional)
                    └───────────────────────────────────────────────────────────────────────┘
                    ┌───────────────────────────── validation ──────────────────────────────┐
                    screen: run suite in sandbox ─► FAIL_TO_PASS / PASS_TO_PASS
                    reject: no failing test · broken collection · blast radius too large
                    build patches: setup.patch · gold.patch · test.patch (hidden tests)
                    verify ×3 from patch files only: visible suite green → hidden tests fail
                            → gold patch makes every F2P pass, no P2P breaks → identical each run
                    └───────────────────────────────────────────────────────────────────────┘
                    ┌─────────────────────────────── output ────────────────────────────────┐
                    tasks.jsonl (SWE-bench-style) · one folder per task · HTML report
                    evaluation harness: oracle / null / any LLM solver
                    └───────────────────────────────────────────────────────────────────────┘
```

## Why this design

The hard part of a task factory is not writing a task, it is **trusting** it. A
task is only useful if (1) the requirement is clear, (2) the reference solution
really works, (3) the tests really fail without it, and (4) the result is the same
every time. So the factory never trusts its own output: every task is rebuilt from
its exported patch files and re-run several times before it is accepted, and the
evaluation harness grades the reference solution (must be 100 %) and an empty
solution (must be 0 %) on every run.

Tasks are mined from code that already exists and already has tests. That gives
three things an LLM-only generator cannot: reference solutions that are known to
be correct, tests written by the project's own developers, and an unlimited,
cheap, deterministic supply. An optional LLM strategy adds genuinely *new*
features on top, and is held to exactly the same validation.

## Task types

| Strategy | What the solver gets | Reference solution | Tests |
|---|---|---|---|
| **feature_removal** — implement a feature | A ticket: signature, documented contract, acceptance criteria. Bodies of 1–3 related functions are stubbed with `NotImplementedError` (signature and docstring kept). | The original implementation | The project's tests that exercise those functions, hidden from the solver |
| **bug_injection** — fix a bug | A user-style bug report: reproduction, actual vs expected result. Never the line or the change. Disclosure level varies (names the function / only the module / symptom only). | Reverting one realistic mutation on a line the tests execute: off-by-one boundary (`<`↔`<=`), inverted condition, wrong operator, off-by-one constant, `and`/`or`, dropped `not`, `min`/`max` mix-up | The tests that catch the bug, hidden from the solver |
| **llm_feature** — build something new *(optional, needs an API key)* | A ticket invented by an LLM, e.g. "support coupons limited to one category" | Written by the LLM, **accepted only if validation proves it** | New tests written by the LLM; must fail before and pass after |

Difficulty (`easy`/`medium`/`hard`) is scored from things that make tasks harder in
practice: number of functions, size and cyclomatic complexity of the reference
solution, number of hidden tests, how much the bug report discloses, and the bug
family (boundary and constant bugs are subtler than a flipped `==`).

## Task format

`tasks.jsonl` follows the SWE-bench schema, so existing harnesses can consume it:

| Field | Meaning |
|---|---|
| `instance_id`, `repo`, `base_commit` | identity; the id is a content hash, so it is stable |
| `problem_statement`, `title` | what the solver reads |
| `setup_patch` | base repo → the solver's starting state (feature removed / bug in, answer-revealing tests hidden). **Grader-side: never show it to a solver** — it contains the removed code. Use `materialize` to produce the solver's view. |
| `gold_patch` | the reference solution |
| `test_patch` | restores the hidden tests at grading time |
| `FAIL_TO_PASS` | tests that fail before and must pass after |
| `PASS_TO_PASS` | tests that must keep passing |
| `difficulty`, `difficulty_score`, `metrics`, `validation` | calibration and audit data |

Each task also gets a folder `out/<run>/tasks/<instance_id>/` with `problem.md`,
`setup.patch`, `gold.patch`, `test.patch` and `meta.json`.

Grading a solution: base repo → `setup.patch` → solver's patch → `test.patch` →
run tests. *Resolved* = all `FAIL_TO_PASS` pass and all `PASS_TO_PASS` still pass.

## Quick start

Requires Python ≥ 3.10, `git`, `pytest`, `coverage` (no other dependencies).

```bash
pip install -e .                       # or: pip install pytest coverage
bash scripts/run_demo.sh               # everything below, ~10 minutes on 2 cores
```

Or step by step:

```bash
# 1. generate 60 validated tasks from the bundled shop codebase
python -m taskfactory generate --repo targets/shopkart --package shopkart --n 60 --seed 42 --out out/shopkart

# 2. grade solvers (oracle must be 100 %, null must be 0 %)
python -m taskfactory evaluate --repo targets/shopkart --package shopkart --tasks out/shopkart/tasks.jsonl --solver oracle
python -m taskfactory evaluate --repo targets/shopkart --package shopkart --tasks out/shopkart/tasks.jsonl --solver null

# 3. repeatability: same seed twice must be byte-identical; different seeds must differ
python -m taskfactory repeatability --repo targets/shopkart --package shopkart --n 30 --seeds 1 2 3

# 4. HTML report
python -m taskfactory report --run out/shopkart --extra out/repeatability/repeatability.json

# see exactly what a solver gets for one task
python -m taskfactory materialize --repo targets/shopkart --package shopkart \
    --tasks out/shopkart/tasks.jsonl --id <instance_id> --dest /tmp/task_view
```

Docker: `docker build -t taskfactory . && docker run --rm -v "$PWD/out:/app/out" taskfactory`

### Using it on your own repository

Any Python project with a pytest suite works:

```bash
python -m taskfactory generate --repo /path/to/project --package mypkg --tests tests --n 100 --seed 1
```

The target is never modified: every run happens in a throw-away copy.

### LLM solver and LLM feature tasks (optional)

Set one key and, optionally, a model. Works with Anthropic, OpenAI or any
OpenAI-compatible endpoint (Gemini, Groq, a local server):

```bash
export ANTHROPIC_API_KEY=...                                  # or
export OPENAI_API_KEY=... OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai TF_LLM_MODEL=gemini-2.5-flash
python -m taskfactory evaluate ... --solver llm
python -m taskfactory generate ... --strategies feature_removal bug_injection llm_feature
```

## Evidence

Produced by `scripts/run_demo.sh` and committed under `out/` (open
`out/shopkart/report.html` for the full interactive report).

| | ShopKart (e-commerce) | splitlite (expense splitting) |
|---|---|---|
| Target test suite | 166 tests | 95 tests |
| Candidates proposed → examined → **accepted** | 274 → 130 → **60** | 219 → 166 → **40** |
| Strategy mix (feature / bug) | 28 / 32 | 20 / 20 |
| Modules covered / distinct functions | 9 / 44 | 6 / 27 |
| Difficulty (easy / medium / hard) | 20 / 16 / 24 | 5 / 17 / 18 |
| Contract holds in all 3 patch-only re-runs | **60 / 60** | **40 / 40** |
| Solver's visible suite green (no answer leak) | 60 / 60 | 40 / 40 |
| Oracle solver (reference patch) | **100 %** | **100 %** |
| Null solver (no change) | **0 %** | **0 %** |
| Injected bugs no test catches (test-gap report) | 3 | 7 |

**Repeatability** (ShopKart, 30 tasks per run): the same seed run twice gives a
byte-identical `tasks.jsonl` (SHA-256 `7a0a209b…`). Different seeds give different
task sets: Jaccard overlap 0.11–0.20 between seeds, 68 distinct tasks across three
seeds. See `out/repeatability/repeatability.json`.

**Variety**: each run covers both strategies, seven bug families, 1-, 2- and
3-function feature tickets, three bug-report disclosure levels and three
difficulty tiers. The sampler caps tasks per function, so no single function
dominates.

**The factory's own tests**: `python -m pytest tests` covers the surgical edits,
test hiding, every mutation operator, deterministic ordering, and an end-to-end
generate → oracle/null → same-seed check.

## Bundled target codebases

Two small but realistic codebases written for the demo (so the whole thing runs
offline, and so no third-party code is executed):

- **`targets/shopkart`** — an e-commerce core: catalog, cart, coupons and discount
  rules, Indian GST, shipping, inventory reservations, order lifecycle, loyalty.
  Matches the brief's example ("add discount codes to a shopping app"). 166 tests.
- **`targets/splitwise_lite`** — expense splitting: equal/share/percent splits,
  a group ledger, debt simplification, quick-add parsing, budgets, recurring
  payments. 95 tests.

## Project layout

```
taskfactory/
  repo.py           AST index of functions (spans, docstrings, signatures, complexity)
  coverage_map.py   which test executes which line (coverage.py dynamic contexts)
  runner.py         sandboxed pytest runs, per-test outcomes from JUnit XML
  edits.py          surgical source edits, git-style diffs, test hiding
  strategies/       feature_removal, bug_injection, llm_feature
  statements.py     tickets and bug reports
  validate.py       screening and patch-only verification with repeats
  pipeline.py       seeded, stratified generation and export
  evaluate.py       grading harness, solvers, repeatability, materialize
  report.py         HTML/Markdown report
  llm.py            dependency-free LLM client (optional)
tests/              the factory's own tests (unit + end-to-end)
targets/            demo codebases
```

## Limitations and next steps

- Python + pytest only today. The pipeline is language-agnostic in structure
  (index → coverage → candidates → sandboxed validation); a new language needs an
  indexer, a mutation set and a test-report parser.
- Mined tasks ask for code that once existed; the LLM strategy covers truly new
  features but needs an API key.
- Sandboxing is a temporary copy plus timeouts. For untrusted repositories, run the
  factory inside the provided Docker image.
