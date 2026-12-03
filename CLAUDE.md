# CLAUDE.md — Coding Task Factory

## North star (read first, every session)
We are building a world-class product that will help millions of developers.
Hold every change to that bar: correct before clever, proven before claimed,
measured before shipped. No shortcuts that a demanding AI lab or a senior
reviewer would reject. If something is uncertain, verify it; never guess or
fabricate numbers, results or capabilities.

Owner: Dhruv Barot. Planning happens in a separate Claude chat; this Claude Code
session executes. Do the step asked, report results plainly (including failures).

## Immediate goal: Innodata AI Hackathon, Track 1 (Coding Task Factory)
Submission deadline: **Sun 6 Dec 2026, 11:55 PM IST** (Hack2Skill dashboard →
Submissions). Official guide (source of truth):
https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM
Submission deck template is on the dashboard → Resources.

### Hard rules from the official guide (non-negotiable)
- Use exactly ONE of: pallets/click (Python, pytest), colinhacks/zod (TS, vitest),
  open-source-parsers/jsoncpp (C++, ctest). Plan: **pallets/click**.
- Start from a real, recent, stable upstream commit (release tag ideal) where the
  build and all existing tests pass. Record the full 40-char hash in task.toml
  `base_commit`. Tasks must NOT start from a modified repository.
- Tasks = NEW features or changes to existing behaviour that do not exist upstream.
  **Bug-fix tasks are out of scope.** Re-implementing removed/stubbed code is out.
- The pipeline (not hand-crafting) produces at least **5 substantively different
  tasks** (different behaviour/rules/interactions, not rewording).
- Harbor **0.25.x** (`pip install "harbor==0.25.*"`), Docker running. Each task folder:
  `instruction.md` (only file the agent sees), `solution/` (reference patch),
  `tests/` (new feature tests, regression list, runners, `fail_to_pass.json`,
  `pass_to_pass.json`), `environment/` (Dockerfile building repo at base_commit),
  `task.toml` (repo, base_commit, licensing metadata).
- Must pass: `harbor run -p <task> -a nop -k 1 -o <out> --no-delete -y` → reward 0.0
  and `harbor run -p <task> -a oracle -k 1 -o <out> --no-delete -y` → reward 1.0.
- No security-exploit tasks, no tests needing network or real credentials.
- Declare every model/tool used in the technical doc. Keys only in env vars.
- Deliverables: runnable source + setup, sample task packages, validation evidence
  (logs, metrics, failure cases, manual fixes; mutation testing strongly
  recommended), technical explanation, walkthrough demo video.
- Judging: implementation & repeatability (run in standardized Docker), validity &
  validation evidence, task quality & novelty.

## Product bar (what makes this world class)
1. Mutation score per task: mutate the reference solution; tests must kill mutants.
2. Independent second solution from instruction.md alone must pass the tests
   (tests check behaviour, not one implementation).
3. Spec coverage check: every tested behaviour is stated in instruction.md; no
   solution leakage.
4. Features grounded in real demand (click issues/feature requests not implemented
   upstream), verified absent upstream.
5. Measured diversity across subsystems and interaction types.
6. Self-repair loop with every failure logged.
7. Record/replay of all model calls → byte-identical re-runs without API keys;
   pinned commit, image digests, Harbor version; one command runs everything.
8. CI that re-runs harbor nop/oracle on every push.
9. Run 2+ real agents through Harbor to show tasks discriminate model ability.
10. Clear 3-minute end-to-end demo video.

## Current code (reuse, don't discard)
`taskfactory/` (Python): sandboxed pytest runner + JUnit parsing, coverage map,
surgical AST edits/diffs, AST mutation engine (`strategies/bug_injection.py` →
reuse for mutation testing of reference solutions), validation, LLM client
(`llm.py`, Anthropic/OpenAI-compatible), `strategies/llm_feature.py` (LLM-invented
features: the basis of the new pipeline). Demo targets in `targets/` and the
feature_removal/bug_injection task types do NOT comply with the rules: keep only as
internal tooling, never as submitted tasks.
