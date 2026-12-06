# Coding Task Factory

An automated pipeline that reads [pallets/click](https://github.com/pallets/click) at a real
release and produces new-feature development tasks, packaged for
[Harbor](https://pypi.org/project/harbor/) 0.25. Innodata AI Hackathon, Track 1.

Every feature answers an open request from click's users. A model writes the requirement, solution
and tests, and the pipeline decides what is accepted: a task is kept only if Harbor itself scores an untouched repository 0.0
and the reference solution 1.0.

- **Proof, one command per claim:** [`docs/PROOF.md`](docs/PROOF.md)
- **Sample tasks:** [`output/tasks/`](output/tasks)
- **Validation evidence:** [`output/REPORT.md`](output/REPORT.md)
- **How and why it works:** [`docs/TECHNICAL_EXPLANATION.md`](docs/TECHNICAL_EXPLANATION.md)

## Setup

You need Docker (running), Git, Python 3.12 or newer, and Harbor 0.25:

```bash
pip install -e ".[test]"        # installs harbor==0.25.* and pytest
python -m taskfactory doctor    # says what is missing and how to fix it
```

## Grade the sample tasks

No model or key needed:

```bash
python -m taskfactory check
```

Or grade one task with Harbor directly:

```bash
harbor run -p output/tasks/<task> -a nop    -k 1 -o jobs --no-delete -y   # reward 0.0
harbor run -p output/tasks/<task> -a oracle -k 1 -o jobs --no-delete -y   # reward 1.0
```

## Run the pipeline

```bash
python -m taskfactory generate --n 5 --seed 4 --hard --out output/new
```

This needs a model. The first one found is used:

| Access | How |
|---|---|
| Anthropic API | `export ANTHROPIC_API_KEY=...` |
| OpenAI or any compatible API | `export OPENAI_API_KEY=...`, optionally `OPENAI_BASE_URL` |
| Claude Code CLI | be logged in to `claude` |

`TF_MODEL` picks the model and `TF_PROVIDER` forces one of `anthropic`, `openai`, `claude-cli`.
Another `--seed` gives a different plan and different tasks. `--hard` keeps only tasks on which a small
model, working through Harbor, fails at least one hidden test. `--source PATH` uses your own clone of click,
checked out at the starting commit. `--resume` continues a run that stopped, for example at a usage limit.

**Without a model**, replay the recorded run. Every validation step runs again for real, and the
packages come out identical:

```bash
python -m taskfactory generate --n 5 --seed 4 --replay
```

## Run everything in Docker

```bash
docker build -t taskfactory .
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
    -v "$PWD:$PWD" -w "$PWD" taskfactory check
```

## A task package

```
click-<feature>/
  instruction.md            the requirement, and all a solver sees
  task.toml                 repository, 40-character base_commit, licence
  environment/Dockerfile    click at that commit, untouched
  solution/                 solution.patch, and solve.sh that applies it
  tests/                    the new tests, fail_to_pass.json, pass_to_pass.json, test.sh, grade.py
```

Reward: 0.0 if any existing test breaks, otherwise the share of feature tests that pass.

## Other repositories (experimental)

`--repo zod` (TypeScript, vitest) and `--repo jsoncpp` (C++, CMake and ctest) run the same pipeline on the
other two starting repositories. Their builds and test suites run inside it, but no task from them is part
of this submission, which uses click as the rules ask for one repository.

## Score AI models on the tasks

```bash
python -m taskfactory benchmark claude-haiku-5-5
```

## Code

```
taskfactory/
  config.py     repository, commit and the variation plan
  demand.py     open user requests from click's issue tracker
  author.py     the prompts, one per role
  llm.py        model access, recording and replay
  source.py     reads the base commit, applies edits, checks novelty upstream
  sandbox.py    runs tests in the same image the tasks use
  mutate.py     deliberately broken versions of a solution
  harbor.py     writes packages and runs Harbor
  pipeline.py   decides what is accepted
  report.py     writes the evidence report
  agent.py      a small coding agent for Harbor
  benchmark.py  scores AI models on the tasks
  doctor.py     checks the machine before a run
  assets/       files that go into every package
tests/          the pipeline's own tests: python -m pytest
```
