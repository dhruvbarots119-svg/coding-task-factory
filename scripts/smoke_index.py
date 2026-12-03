"""Smoke test: index the target repo and build its coverage map."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taskfactory.coverage_map import build_coverage_map, tests_for_lines  # noqa: E402
from taskfactory.repo import index_repo  # noqa: E402

root = Path(sys.argv[1])
pkg = sys.argv[2]
idx = index_repo(root, [pkg])
print("functions", len(idx.functions), idx.commit[:8])
t = time.time()
cm = build_coverage_map(root, [pkg], ["tests"], cache_file=Path(sys.argv[3]))
print("coverage secs", round(time.time() - t, 1), "tests", len(cm["tests"]))
covered = [f for f in idx.functions
           if tests_for_lines(cm, f.module_path, f.body_start, f.end_lineno)]
print("functions with tests", len(covered))
f = next(f for f in idx.functions if f.qualname == "chunked")
print(f.signature, f.body_start, f.end_lineno,
      tests_for_lines(cm, f.module_path, f.body_start, f.end_lineno)[:5])
