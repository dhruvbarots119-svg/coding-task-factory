# Demo video script (about 3 minutes)

Before recording, start Docker (`colima start`), open a terminal in this folder and run
`source .venv/bin/activate`. Record the screen with Cmd+Shift+5.

| Time | Show | Say |
|---|---|---|
| 0:00 | `README.md` | "This pipeline reads the real click 8.5.1 release and creates new-feature coding tasks from what click's users ask for. A model writes them, and the pipeline decides which ones are good enough." |
| 0:20 | Start `python -m taskfactory generate --n 5 --seed 4 --out .cache/demo --replay` (first run `cp -R output .cache/demo`) | "This replays a recorded run without a model, so anyone can repeat it. Every test and Harbor check runs for real." |
| 0:50 | The log, sped up in editing | "Each feature comes from a real user request. Here a small AI model tries the task; when it passes, the pipeline finds mistakes the tests missed and adds tests for them." |
| 1:30 | `output/tasks/click-named-help-sections/instruction.md` | "Users have asked for help sections for years. This is all a solver sees: a use case, an example and numbered rules." |
| 1:50 | The `solution` and `tests` folders, then `task.toml` | "Each task has a reference patch, new tests, the list of existing tests and the exact starting commit." |
| 2:10 | End of the log | "Harbor gives 0.0 to an untouched repository and 1.0 to the reference solution, for all five tasks." |
| 2:30 | `output/REPORT.md` | "The tests also catch deliberately broken solutions, and the report shows what went wrong on the way." |
