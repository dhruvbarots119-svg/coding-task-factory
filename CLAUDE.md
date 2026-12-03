# Handoff: Coding Task Factory (Innodata AI Hackathon)

Owner: Dhruv Barot. Planning happens in a separate Claude chat; this Claude Code
session does the execution. Keep replies short and do exactly the step asked.

## Goal and deadline
Innodata AI Hackathon, *Coding Task Factory* track. Submit on the Innodata
Participant Dashboard by **6 Dec 2026, 11:59 PM IST**: working solution, source
code, setup instructions, sample outputs, validation evidence, brief technical
explanation. Prizes ₹5L / ₹3L / ₹2L (one ranking across both tracks).

## State (built and verified on 3 Dec)
- `taskfactory/` generates SWE-bench-style tasks from any pytest codebase:
  feature-implementation tasks (stubbed functions) and bug-fix tasks (one realistic
  mutation), plus an optional LLM "new feature" strategy.
- Every task: FAIL_TO_PASS / PASS_TO_PASS, setup/gold/test patches, hidden tests,
  verified 3x from patch files alone.
- Demo targets in `targets/` (shopkart, splitwise_lite), written by us.
- Results committed in `out/`: shopkart 60 tasks, splitlite 40; oracle 100 %,
  null 0 %, 100 % stable, same seed -> identical sha256, cross-seed Jaccard 0.11-0.20.
- `python -m pytest tests` -> 15 passed. Full demo: `bash scripts/run_demo.sh` (~11 min).
- Docs: `README.md`, `docs/TECHNICAL_OVERVIEW.md` + `.pdf`, `out/*/report.html`.

## Open items (do only when asked)
1. LLM evidence: needs a key (e.g. free Gemini):
   `export OPENAI_API_KEY=... OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai TF_LLM_MODEL=gemini-2.5-flash`
   then `python -m taskfactory evaluate --repo targets/shopkart --package shopkart --tasks out/shopkart/tasks.jsonl --solver llm`
   and regenerate reports. Never write keys into files.
2. Optional: `--strategies feature_removal bug_injection llm_feature` run.
3. Push to a **private** GitHub repo only if Dhruv asks.
4. Submission zip: `git archive --format=zip --prefix=coding-task-factory/ -o ../coding-task-factory.zip HEAD`.

## Rules
- Python 3.10+, needs git, pytest, coverage. Run everything from repo root.
- Don't change results in `out/` by hand; regenerate with the CLI.
- Don't fabricate numbers in README; update them from `out/*/REPORT.md`.
