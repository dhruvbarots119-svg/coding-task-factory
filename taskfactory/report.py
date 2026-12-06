"""Writes the validation evidence of a run to REPORT.md, from recorded results only."""

from __future__ import annotations

import json
import re
from itertools import combinations
from pathlib import Path

STOP = set("the a an and or of to in is are be it that this with for on as by if when not no must "
           "its from at which one any each was has have does do can will click command option "
           "value example default existing behaviour".split())


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z_]{3,}", text.lower()) if w not in STOP}


def build(out: Path) -> Path:
    run = json.loads((out / "run.json").read_text())
    done = [t for t in run["tasks"] if t["accepted"]]
    usage = [json.loads(p.read_text()) for p in (out / "recordings").rglob("*.json")]
    tokens_in = sum(u["usage"].get("input_tokens", 0) for u in usage)
    tokens_out = sum(u["usage"].get("output_tokens", 0) for u in usage)
    lines = [
        "# Validation evidence", "",
        f"Generated from `run.json` by `python -m taskfactory report`. {len(done)} of "
        f"{len(run['tasks'])} tasks accepted.", "",
        f"- Repository: {run['repository']} {run['version']}, commit `{run['base_commit']}`",
        f"- Existing tests that pass on the untouched commit, three runs out of three: "
        f"{run['existing_tests']}",
        f"- Model: {run['model']} through {run['provider']}, {len(usage)} calls, "
        f"{tokens_in:,} input and {tokens_out:,} output tokens",
        f"- Seed: {run['seed']}", "",
        "## Validation matrix", "",
        "| Task | Harbor nop | Harbor oracle | Feature tests | Regression tests | Broken solutions "
        "caught | Blind attempt |", "|---|---|---|---|---|---|---|"]
    for t in done:
        m, b = t["mutation"], t["blind"]
        lines.append(f"| {t['task']} | {t['harbor']['nop']['reward']} | "
                     f"{t['harbor']['oracle']['reward']} | {t['feature_tests']} | "
                     f"{t['regression_tests']} | {m['caught']}/{m['total']} | "
                     f"{b['passed']}/{b['total']} |")
    lines += ["", "*Blind attempt*: a separate model call that sees only the requirement and the "
              "original source, and has one try without running anything. It shows whether the "
              "requirement alone is enough; it is not a condition for accepting a task.", "",
              "## Variation and demand", "",
              "Every feature answers an open request on the library's issue tracker.", "",
              "| Task | Area | Kind of change | Asked for by users |", "|---|---|---|---|"]
    lines += [f"| {t['task']} | {t['area']} | {t['kind']} | [#{t['request']['number']}]"
              f"({t['request']['url']}) {t['request']['title']} ({t['request']['upvotes']} upvotes, "
              f"{t['request']['comments']} comments) |" for t in done]
    text = {t["task"]: words((out / "tasks" / t["task"] / "instruction.md").read_text()) for t in done}
    pairs = [(len(text[a] & text[b]) / len(text[a] | text[b]), a, b) for a, b in combinations(text, 2)]
    if pairs:
        top = max(pairs)
        lines += ["", f"Word overlap between requirements (0 = nothing shared, 1 = identical): highest "
                  f"{top[0]:.2f} (`{top[1]}` and `{top[2]}`), average "
                  f"{sum(p[0] for p in pairs) / len(pairs):.2f}."]
    if (out / "benchmark.json").exists():
        scores = json.loads((out / "benchmark.json").read_text())
        lines += ["", "## How AI models score", "", "Each model worked on each task once, through Harbor, "
                  "seeing only the requirement and the repository. 1.00 = every hidden test passes.", "",
                  "| Task | " + " | ".join(scores) + " |", "|---|" + "---|" * len(scores)]
        for t in done:
            cells = [scores[m].get(t["task"]) for m in scores]
            lines.append(f"| {t['task']} | " + " | ".join(
                f"{c['reward']:.2f}" if c else "not run" for c in cells) + " |")
    lines += ["", "## What went wrong on the way", "",
              "Every rejection and correction below was handled by the pipeline.", ""]
    for t in run["tasks"]:
        lines += [f"### Slot {t['slot']}: {t.get('task', 'no task accepted')}", ""]
        lines += [f"- {e['event']}" for e in t["events"]]
        lines.append("")
    lines += ["## Broken solutions the tests did not catch", ""]
    for t in done:
        lines += [f"- `{t['task']}` {m['path']}:{m['line']} ({m['change']}): `{m['code']}`"
                  for m in t["mutation"]["survivors"]]
    path = out / "REPORT.md"
    path.write_text("\n".join(lines) + "\n")
    return path
