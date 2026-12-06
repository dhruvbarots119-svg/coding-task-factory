# Proof

Every claim here can be checked with one command or one file. Numbers come from
[`output/REPORT.md`](../output/REPORT.md) and [`output/run.json`](../output/run.json).

| What the judges look for | What we have | Check it yourself |
|---|---|---|
| Runs in Docker, repeatable | The whole run replays without a model, and the 5 task packages come out identical | `python -m taskfactory generate --n 5 --seed 4 --replay` |
| Valid tasks | Harbor gives 0.0 to the untouched repository and 1.0 to the reference solution, for all 5 | `python -m taskfactory check` |
| Real starting point | click 8.5.1, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, untouched; all 2,434 of its passing tests still pass with each solution | same command |
| Tests that catch mistakes | 317 feature tests catch 194 of 199 deliberately broken solutions | [`REPORT.md`](../output/REPORT.md), last section |
| Clear requirements | A model that saw only the requirement passed every hidden test on 4 of 5 tasks, and 62 of 67 on the fifth, in one try without running anything | [`REPORT.md`](../output/REPORT.md), "Blind attempt" |
| Realistic features | Each one answers an open request on click's issue tracker. Help sections were first requested in 2015 | links in [`REPORT.md`](../output/REPORT.md) |
| New features | Checked against click's code, all its branches, its changelog and its full documentation | `taskfactory/source.py`, `author.already_exists` |
| Different tasks | Five areas of click and five user requests; no two solutions add the same function | [`REPORT.md`](../output/REPORT.md), "Variation and demand" |
| Reliable pipeline | 30 tests, including failing models, bad keys, Docker or Harbor breaking, and a full disk | `python -m pytest` |

## Difficulty, measured

While each task was made, a small model (Claude Haiku 5.5) worked on it through Harbor. On two tasks it
failed hidden tests outright. On the other three it passed, so the pipeline read its solution, found real
mistakes the tests missed, and added tests that catch them. One idea it solved twice was rejected as too easy.

A fresh attempt by the same small model later passed all five tasks. So the tasks catch real mistakes,
but a capable agent that runs the tests can still finish them. They measure whether an AI can complete
realistic, clearly specified work, not where the strongest models stop.

## What we have not shown

- The sample run was paused by model usage limits and a lost internet connection, and resumed with `--resume`.
- New tasks were generated through the Claude Code CLI only. The API-key paths are tested against local
  fake servers, not the real services.
- Everything ran on an ARM Mac. It has not yet been run on an Intel/AMD machine.
- zod and jsoncpp support is experimental: their tests build and run inside the pipeline, but no task
  from them is part of this submission.
