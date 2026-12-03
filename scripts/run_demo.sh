#!/usr/bin/env bash
# Full demo: generate tasks from both bundled targets, grade the oracle and
# null solvers, prove repeatability, and build the HTML reports.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
N_SHOP=${N_SHOP:-60}
N_SPLIT=${N_SPLIT:-40}

$PY -m taskfactory generate --repo targets/shopkart --package shopkart \
    --n "$N_SHOP" --seed 42 --out out/shopkart
$PY -m taskfactory generate --repo targets/splitwise_lite --package splitlite --name splitlite \
    --n "$N_SPLIT" --seed 42 --out out/splitlite

for run in shopkart:targets/shopkart:shopkart splitlite:targets/splitwise_lite:splitlite; do
  IFS=: read -r name repo pkg <<<"$run"
  for solver in oracle null; do
    $PY -m taskfactory evaluate --repo "$repo" --package "$pkg" --name "$name" \
        --tasks "out/$name/tasks.jsonl" --solver "$solver"
  done
  if [[ -n "${ANTHROPIC_API_KEY:-}${OPENAI_API_KEY:-}" ]]; then
    $PY -m taskfactory evaluate --repo "$repo" --package "$pkg" --name "$name" \
        --tasks "out/$name/tasks.jsonl" --solver llm
  fi
done

$PY -m taskfactory repeatability --repo targets/shopkart --package shopkart \
    --n 30 --seeds 1 2 3 --out out/repeatability

$PY -m taskfactory report --run out/shopkart --extra out/repeatability/repeatability.json
$PY -m taskfactory report --run out/splitlite
echo "Reports: out/shopkart/report.html  out/splitlite/report.html"
