# Slide text (for the hackathon template)

## 1. Title
**Coding Task Factory**
Realistic feature tasks for AI coders, from what real users ask for.
Innodata AI Hackathon, Track 1. Dhruv Barot.

## 2. The problem
- Testing AI coding tools needs realistic tasks, with a correct answer and tests that prove it.
- Writing them by hand is slow. Reusing old bugs or old pull requests means a model may have seen the answer.

## 3. What we built
- An automated pipeline that reads pallets/click 8.5.1 at its real release commit.
- It turns open feature requests from click's issue tracker into Harbor 0.25 task packages:
  requirement, reference solution, hidden tests, Dockerfile and task.toml.

## 4. How it works
1. Pick an area of click, then an open user request for it.
2. Check that the feature does not exist anywhere upstream: code, branches, changelog, documentation.
3. Separate model calls write the requirement, the solution and the tests. The solution and test authors never see each other's work.
4. Run everything in Docker. A reviewer settles disagreements from the requirement alone.
5. Mutation testing, five stability runs, and a blind attempt from the requirement only.
6. A small AI model attempts the task through Harbor. If it passes, the pipeline adds tests for the mistakes it finds.
7. Harbor must give 0.0 to the untouched repository and 1.0 to the reference solution.

## 5. The five tasks
| Task | User request |
|---|---|
| Named help sections | #373, requested since 2015 |
| Parameter types from already-parsed values | #928 dynamic choice options |
| Whole command tree export | #2992 |
| Reusable error reporter | #531 |
| Declared parameter processing order | #730 |
Five areas of click, five requests, no shared new functions.

## 6. Proof
- Harbor: nop 0.0 and oracle 1.0 on all 5, also from a fresh copy of the submission.
- All 2,434 existing click tests still pass with each solution.
- 317 hidden tests catch 194 of 199 deliberately broken solutions.
- The whole run replays in Docker without any AI model, with identical packages.
- 30 tests for the pipeline itself.

## 7. Honest limits
- A small AI model failed hidden tests during generation, but a fresh attempt later passed all five.
- Built and tested on one Mac. API-key access is tested only against local fake servers.
- zod and jsoncpp support works but is experimental, and not in this submission.

## 8. Next steps
- Harder tasks that separate strong models from weak ones.
- Models from other providers, to avoid one model judging its own work.
- Any repository without hand-written setup, and hundreds of tasks per run.

## 9. Tools and models
Claude Sonnet 5.5 (generation) and Claude Haiku 5.5 (difficulty check) through the Claude Code CLI;
Harbor 0.25, Docker, Git, pytest, ruff. Claude Code was used to build the pipeline.
