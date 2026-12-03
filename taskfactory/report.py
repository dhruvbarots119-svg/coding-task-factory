"""HTML + Markdown report for a generation run: what was produced, how it was
validated, how solvers did, and whether generation is repeatable."""

from __future__ import annotations

import html
import json
from collections import Counter
from pathlib import Path

from .pipeline import load_tasks

CSS = """
.viz-root{color-scheme:light;--surface-1:#fff;--surface-2:#f6f6f4;--border:#e3e3df;
--text-primary:#191919;--text-secondary:#666;--series-1:#257de0;--good:#008a17;--bad:#ec4647;
font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--surface-1);
color:var(--text-primary);max-width:1100px;margin:0 auto;padding:28px 20px 80px}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{
color-scheme:dark;--surface-1:#191919;--surface-2:#222;--border:#333;--text-primary:#efefef;
--text-secondary:#9c9c9c;--series-1:#338ced;--good:#0aac23;--bad:#eb6263}}
body{margin:0;background:var(--surface-1)}
h1{font-size:28px;margin:0 0 4px}h2{font-size:20px;margin:40px 0 12px;padding-top:8px;
border-top:1px solid var(--border)}h3{font-size:15px;margin:0 0 10px}
.sub{color:var(--text-secondary);margin:0 0 20px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.tile{background:var(--surface-2);border-radius:10px;padding:14px 16px}
.tile .v{font-size:28px;font-weight:650;font-variant-numeric:tabular-nums}
.tile .l{color:var(--text-secondary);font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:24px}
.chart{background:var(--surface-2);border-radius:10px;padding:16px}
.row{display:grid;grid-template-columns:150px 1fr 44px;align-items:center;gap:8px;
margin:5px 0;font-size:13px;position:relative}
.row .lab{color:var(--text-secondary);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.row .track{height:14px}
.row .bar{height:14px;background:var(--series-1);border-radius:0 4px 4px 0;min-width:2px}
.row .num{font-variant-numeric:tabular-nums;text-align:right}
.row:hover .bar{filter:brightness(1.15)}
.row .tip{display:none;position:absolute;left:160px;top:-30px;background:var(--text-primary);
color:var(--surface-1);padding:3px 8px;border-radius:6px;font-size:12px;white-space:nowrap;z-index:2}
.row:hover .tip{display:block}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--border);vertical-align:top}
th{color:var(--text-secondary);font-weight:600}
th.n,td.n{text-align:right;font-variant-numeric:tabular-nums}
.ok{color:var(--good);font-weight:600}.bad{color:var(--bad);font-weight:600}
pre{background:var(--surface-2);padding:12px;border-radius:8px;overflow:auto;font-size:12.5px;
white-space:pre-wrap}
details{background:var(--surface-2);border-radius:10px;padding:10px 14px;margin:10px 0}
summary{cursor:pointer;font-weight:600}
.pill{display:inline-block;padding:1px 8px;border-radius:99px;border:1px solid var(--border);
font-size:12px;color:var(--text-secondary)}
input{padding:6px 10px;border:1px solid var(--border);border-radius:8px;background:var(--surface-1);
color:var(--text-primary);width:260px;margin-bottom:8px}
"""

JS = """
const q=document.getElementById('q');
if(q){q.addEventListener('input',()=>{const v=q.value.toLowerCase();
document.querySelectorAll('#tasktable tbody tr').forEach(r=>{
r.style.display=r.textContent.toLowerCase().includes(v)?'':'none'})})}
"""


def e(x) -> str:
    return html.escape(str(x))


def bars(title: str, counts: dict, unit: str = "tasks", order=None) -> str:
    if order:
        items = [(k, counts[k]) for k in order if k in counts]
    else:
        items = sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0])))
    mx = max([v for _, v in items] or [1])
    rows = "".join(
        f'<div class="row"><span class="lab" title="{e(k)}">{e(k)}</span>'
        f'<span class="track"><div class="bar" style="width:{100 * v / mx:.1f}%"></div></span>'
        f'<span class="num">{v}</span><span class="tip">{e(k)}: {v} {unit}</span></div>'
        for k, v in items)
    return f'<div class="chart"><h3>{e(title)}</h3>{rows}</div>'


def tile(value, label) -> str:
    return f'<div class="tile"><div class="v">{e(value)}</div><div class="l">{e(label)}</div></div>'


def _load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def build_report(run: Path, extra: list[Path] = ()) -> str:
    tasks = load_tasks(run / "tasks.jsonl")
    glog = _load(run / "generation_log.json") or {}
    evals = {p.stem.replace("eval_", ""): _load(p) for p in sorted(run.glob("eval_*.json"))}
    rep = None
    for p in list(extra) + [run.parent / "repeatability" / "repeatability.json"]:
        if p.exists() and p.name == "repeatability.json":
            cand = _load(p)
            if cand.get("target") in (None, glog.get("target")):
                rep = cand
                break
    n = len(tasks)
    strategies = Counter(t.strategy for t in tasks)
    kinds = Counter((t.kind.split(":")[0] if t.strategy == "bug_injection" else t.kind)
                    for t in tasks)
    modules = Counter(t.module_path for t in tasks)
    funcs = Counter(x for t in tasks for x in t.targets)
    diff = Counter(t.difficulty for t in tasks)
    disclosure = Counter(t.metrics.get("disclosure") for t in tasks if t.metrics.get("disclosure"))
    stable = sum(t.validation.get("stable", False) for t in tasks)
    green = sum(t.validation.get("visible_suite_green", False) for t in tasks)
    rej = glog.get("rejections", {})
    examined = glog.get("candidates_examined", 0)

    o = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         f'<title>Coding Task Factory report - {e(glog.get("target", ""))}</title>',
         f'<style>{CSS}</style></head><body><main class="viz-root">',
         f'<h1>Coding Task Factory - run report</h1>',
         f'<p class="sub">Target <b>{e(glog.get("target"))}</b> @ <code>{e(str(glog.get("commit"))[:20])}</code>'
         f' · seed {e(glog.get("seed"))} · {e(glog.get("baseline_tests"))} tests in target suite'
         f' · generated in {e(glog.get("seconds"))} s</p>',
         '<div class="tiles">',
         tile(n, "validated tasks"),
         tile(len(funcs), "distinct functions targeted"),
         tile(len(modules), "modules covered"),
         tile(f"{stable}/{n}", f"stable across {glog.get('repeats', '?')} repeated runs"),
         tile(f"{green}/{n}", "solver's visible suite is green (no answer leak)")]
    if "oracle" in evals:
        tile_v = f"{evals['oracle']['summary']['resolve_rate'] * 100:.0f}%"
        o.append(tile(tile_v, "reference solutions pass (oracle)"))
    if "null" in evals:
        o.append(tile(f"{evals['null']['summary']['resolve_rate'] * 100:.0f}%",
                      "unchanged code passes (null) - must be 0"))
    if rep:
        o.append(tile("yes" if rep["same_seed_identical"] else "NO",
                      "same seed → byte-identical tasks"))
    o.append("</div>")

    o.append("<h2>What was generated</h2><div class='grid'>")
    o.append(bars("Tasks by strategy", strategies))
    o.append(bars("Tasks by type (bug family / feature size)", kinds))
    o.append(bars("Tasks by difficulty tier", diff, order=["easy", "medium", "hard"]))
    o.append(bars("Tasks by module", modules))
    if disclosure:
        o.append(bars("Bug reports by disclosure level", disclosure,
                      order=["pinpointed", "module", "symptom"]))
    f2p = Counter(("1" if len(t.FAIL_TO_PASS) == 1 else "2-3" if len(t.FAIL_TO_PASS) <= 3 else
                   "4-10" if len(t.FAIL_TO_PASS) <= 10 else "11+") for t in tasks)
    o.append(bars("Hidden failing tests per task (FAIL_TO_PASS)", f2p, order=["1", "2-3", "4-10", "11+"]))
    o.append("</div>")

    o.append("<h2>Validation funnel</h2>")
    o.append("<p class='sub'>Every candidate runs the full test suite in a throw-away sandbox. "
             "Survivors are rebuilt from their exported patch files alone and re-run "
             f"{e(glog.get('repeats', '?'))}× to prove the contract and catch flakiness.</p>")
    funnel = {"candidates proposed": glog.get("candidates_total", 0),
              "candidates examined": examined, "accepted as tasks": n}
    o.append("<div class='grid'>")
    o.append(bars("Funnel", funnel, "candidates", order=list(funnel)))
    if rej:
        o.append(bars("Rejection reasons", rej, "candidates"))
    o.append("</div>")

    gaps = glog.get("test_gaps") or []
    if gaps:
        o.append("<h2>Bonus: gaps found in the target's test suite</h2>"
                 "<p class='sub'>These injected bugs were not caught by any existing test, so they "
                 "could not become tasks. Each one is a concrete place where the project's tests "
                 "should be strengthened.</p><table><thead><tr><th>Function</th><th>Line</th>"
                 "<th>Undetected change</th></tr></thead><tbody>")
        for g in gaps:
            o.append(f"<tr><td><code>{e(g['function'])}</code></td><td>{g['line']}</td>"
                     f"<td><code>{e(g['change'])}</code></td></tr>")
        o.append("</tbody></table>")

    if evals:
        o.append("<h2>Solver evaluation</h2><table><thead><tr><th>Solver</th><th>Slice</th>"
                 "<th class='n'>Resolved</th><th class='n'>Total</th><th class='n'>Rate</th></tr>"
                 "</thead><tbody>")
        for name, ev in evals.items():
            for k, v in ev["summary"]["breakdown"].items():
                o.append(f"<tr><td>{e(name)}</td><td>{e(k)}</td><td class='n'>{v['resolved']}</td>"
                         f"<td class='n'>{v['total']}</td><td class='n'>{v['rate'] * 100:.0f}%</td></tr>")
        o.append("</tbody></table>")

    if rep:
        o.append("<h2>Repeatability and variety</h2><table><thead><tr><th>Check</th><th>Result</th>"
                 "</tr></thead><tbody>")
        cls = "ok" if rep["same_seed_identical"] else "bad"
        o.append(f"<tr><td>Same seed, two runs</td><td class='{cls}'>"
                 f"{'identical' if rep['same_seed_identical'] else 'different'} "
                 f"(sha256 {e(rep['same_seed_sha256'][:16])}…)</td></tr>")
        for k, v in rep["jaccard_between_seeds"].items():
            o.append(f"<tr><td>Overlap {e(k)} (Jaccard)</td><td>{v:.2f}</td></tr>")
        o.append(f"<tr><td>Distinct tasks across all runs</td><td>{rep['distinct_tasks_across_runs']}"
                 f" (runs of {rep['tasks_per_run']})</td></tr></tbody></table>")

    o.append("<h2>All tasks</h2><input id='q' placeholder='Filter tasks…'>"
             "<table id='tasktable'><thead><tr><th>Task</th><th>Title</th><th>Type</th>"
             "<th>Difficulty</th><th class='n'>F2P</th><th class='n'>P2P</th>"
             "<th class='n'>Gold +/-</th></tr></thead><tbody>")
    for t in tasks:
        o.append(f"<tr><td><code>{e(t.instance_id)}</code></td><td>{e(t.title)}</td>"
                 f"<td>{e(t.kind)}</td><td>{e(t.difficulty)} ({t.difficulty_score})</td>"
                 f"<td class='n'>{len(t.FAIL_TO_PASS)}</td><td class='n'>{len(t.PASS_TO_PASS)}</td>"
                 f"<td class='n'>+{t.metrics['gold_lines_added']}/-{t.metrics['gold_lines_removed']}</td></tr>")
    o.append("</tbody></table>")

    o.append("<h2>Sample tasks</h2>")
    samples, seen = [], set()
    for t in sorted(tasks, key=lambda t: (t.strategy, t.difficulty)):
        key = (t.strategy, t.difficulty)
        if key not in seen:
            seen.add(key)
            samples.append(t)
    for t in samples:
        o.append(f"<details><summary>{e(t.title)} <span class='pill'>{e(t.strategy)}</span> "
                 f"<span class='pill'>{e(t.difficulty)}</span></summary>"
                 f"<h3>Problem statement (what the solver sees)</h3><pre>{e(t.problem_statement)}</pre>"
                 f"<h3>Reference solution (gold.patch)</h3><pre>{e(t.gold_patch)}</pre>"
                 f"<h3>Hidden tests restored at grading (test.patch)</h3><pre>{e(t.test_patch)}</pre>"
                 f"<h3>Grading contract</h3><pre>FAIL_TO_PASS ({len(t.FAIL_TO_PASS)}):\n"
                 + e("\n".join(t.FAIL_TO_PASS)) +
                 f"\n\nPASS_TO_PASS: {len(t.PASS_TO_PASS)} tests\nValidation: "
                 f"{e(json.dumps(t.validation))}</pre></details>")
    o.append(f"<script>{JS}</script></main></body></html>")
    out = run / "report.html"
    out.write_text("".join(o), encoding="utf-8")

    md = [f"# Run report: {glog.get('target')} (seed {glog.get('seed')})", "",
          f"- Validated tasks: **{n}** from {glog.get('candidates_total')} candidates "
          f"({examined} examined)",
          f"- Strategies: {dict(strategies)}", f"- Difficulty: {dict(diff)}",
          f"- Modules covered: {len(modules)}, distinct functions: {len(funcs)}",
          f"- Stable across {glog.get('repeats')} repeats: {stable}/{n}; visible suite green: {green}/{n}",
          f"- Rejections: {rej}"]
    for name, ev in evals.items():
        md.append(f"- Solver `{name}`: {ev['summary']['resolved']}/{ev['summary']['tasks']} resolved")
    if rep:
        md.append(f"- Same seed twice identical: {rep['same_seed_identical']}; "
                  f"cross-seed Jaccard: {rep['jaccard_between_seeds']}")
    (run / "REPORT.md").write_text("\n".join(md) + "\n")
    return str(out)
