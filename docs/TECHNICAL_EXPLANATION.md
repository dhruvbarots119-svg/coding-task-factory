# Technical explanation

## The idea

A model can write a feature request, a solution and tests that agree with each other and are
still all wrong. So the pipeline never asks one reply to vouch for itself. The requirement,
the solution and the tests come from separate model calls, and the engineer and the tester never
see each other's work. When both follow the requirement and end up agreeing, the requirement was
clear. When they disagree, a reviewer decides from the requirement alone which side is wrong, and
any gap in the requirement is closed in writing.

Everything after that is mechanical: real test runs in Docker, deliberately broken solutions, and
Harbor's own verdict.

## Steps for each task

1. **Plan.** A seeded plan gives each task its own area of click.
2. **Propose.** The model picks one open request from click's issue tracker and designs the feature that
   answers it. Requests with an open pull request are left out, and no request is used twice.
3. **Novelty.** Every new public name is searched for in the package and changelog on every upstream
   branch. A reviewer then reads click's full documentation and examples, and the idea is dropped if
   any main part of it already exists, even only as a recipe.
4. **Write.** Requirement, then solution and tests, independently.
5. **Settle.** Tests run without the solution (all must fail), with it (all must pass), and the
   existing suite runs with it (nothing may break). Problems go back to the author at fault, for at
   most six rounds. After that the idea is dropped and a new one is proposed.
6. **Audit.** A reviewer lists anything the tests expect that the requirement does not say.
7. **Mutation testing.** Up to 40 broken versions of the solution are made by changing the lines it
   added: flipped comparisons, dropped conditions, changed constants, removed errors. The tests must
   catch at least 80 %. Survivors are sent back so the tests can be strengthened.
8. **Stability and editing.** Every feature test must pass five more times. The requirement is then
   edited to remove repetition and implementation detail.
9. **Hard mode** (`--hard`, used for the sample). A small model works on the task through Harbor, as an
   agent that runs commands in the task's container. If it passes every hidden test, the tester reads its
   solution, looks for real mistakes the tests miss, and adds tests for them. If it is still right after two
   tries, the task is rejected as too easy.
10. **Blind attempt.** A new call tries the task from the requirement only, in one go. Failures are
   checked for gaps in the requirement, which are closed. The score is evidence, not a filter.
11. **Harbor.** The finished package is graded with the `nop` and `oracle` agents. Anything other
   than 0.0 and 1.0 rejects the task.

## Design decisions

- **Click 8.5.1**, the latest release when we started. Its suite runs in seconds, so every idea
  can be tested many times.
- **One image everywhere.** The pipeline tests ideas in the same Dockerfile that ships with each
  task, so the list of passing tests is the one the judges will see. The image adds `less`, because
  click's pager tests fail without it.
- **The grader protects itself.** Before grading, the existing tests and configuration are restored
  from the starting commit, so editing them gains nothing. Tests run in a separate process, and a
  crash counts as a failure.
- **Recorded replies.** Models are not repeatable, so every reply is saved. `--replay` runs the
  whole validation again without a model and rebuilds the same packages.

## Task variation

Two tasks in a run never share an area of click or a user request. `output/REPORT.md` lists the area,
the kind of change and the request behind each task, plus the word overlap between requirements.

The sample run uses seed 4 in hard mode, because the five areas it selects all have open feature requests. Other
seeds also pick areas such as prompts and the test runner, where users ask for little.

## When something fails

- A failed model call is tried again. A usage limit, a bad key, or Docker or Harbor breaking stops the
  task cleanly, and `--resume` continues from the recorded replies.
- Any other error costs one idea, never the run.
- `python -m taskfactory doctor` checks the machine first, and every run starts with it.

## Other repositories

The same pipeline runs on zod (TypeScript) and jsoncpp (C++), chosen with `--repo`. Each repository has a
profile in `config.py`: its starting commit, Dockerfile, how tests are run and parsed, and areas.
jsoncpp feature tests are separate programs built against the library; zod tests run through vitest with
type checking off, since tasks are about runtime behaviour. This is experimental and not part of the
submission.

## Manual work and corrections

No requirement, solution or test was edited by hand. What we changed was the pipeline, after reading
its output, and the affected steps were then run again:

- The first sample run let the model invent features. They now come from real user requests.
- The first novelty check compared names only, and rejected ideas for reusing common parameter names.
- The second read only headings of click's documentation. It let through two ideas that click partly
  offers already. With the full text, the pipeline rejected both and replaced them.
- Requirements had collected implementation detail during corrections, so the editing step was added.
- An example showed an error message without click's blank line, so the editing step now checks that.
- In hard mode, an early version let sharper tests replace existing ones. The pipeline now refuses that,
  and the affected task was regenerated from that point.
- The first sample runs left the local clone at the newest upstream commit. It is now checked out at the
  starting commit, as the rules require.

## Assumptions

- Novelty is judged against click's own branches, documentation and changelog. Third-party packages
  and open pull requests are not searched.
- Solutions change only `src/click/`.
- Some broken versions behave exactly like the original, so 100 % is not always reachable.
- The `CliRunner` task uses threads, so the number of broken solutions caught can differ by one or two
  between runs. The task packages themselves are identical.

## Models, tools and reused components

- **Models:** the model and provider of each run are in `output/run.json` and `REPORT.md`.
- **Coding agent:** Claude Code was used to build this pipeline.
- **Tools:** Harbor 0.25, Docker, Git, pytest, the Anthropic Python library, and ruff to format solutions the way click does.
- **Repository:** pallets/click, BSD-3-Clause. Its public issue tracker supplies the feature requests.
