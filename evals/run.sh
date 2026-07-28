#!/bin/bash
# Headless eval runner for the ship-to-signal skills.
# Usage: evals/run.sh [case-id|all]   (env: EVAL_MODEL=sonnet, EVAL_MAX_TURNS=100, EVAL_OUT=dir)
# Each case: fresh fixture sandbox -> seed frozen upstream artifacts -> claude -p per prompt -> deterministic grade.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
MODEL="${EVAL_MODEL:-sonnet}"
MAX_TURNS="${EVAL_MAX_TURNS:-100}"
WANT="${1:-all}"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="${EVAL_OUT:-$REPO/evals/.results/$STAMP}"
mkdir -p "$OUT"

command -v claude >/dev/null || { echo "claude CLI not found (npm i -g @anthropic-ai/claude-code)"; exit 2; }
python3 -c "import yaml" 2>/dev/null || { echo "PyYAML missing (pip install pyyaml)"; exit 2; }

CASE_IDS="$(python3 -c "
import json,sys
cases=json.load(open('$REPO/evals/cases.json'))['cases']
print('\n'.join(c['id'] for c in cases))")"

overall=0
summary=""
for CASE in $CASE_IDS; do
  if [ "$WANT" != "all" ] && [ "$WANT" != "$CASE" ]; then continue; fi
  echo "=== $CASE (model: $MODEL) ==="
  SB="$(mktemp -d "${TMPDIR:-/tmp}/sts-eval-$CASE-XXXX")"
  mkdir -p "$SB/repo"
  rsync -a --exclude 'examples/.build' --exclude 'evals/.results' --exclude '.git' "$REPO/" "$SB/repo/"
  bash "$SB/repo/examples/build_fixture.sh" >/dev/null
  mv "$SB/repo/examples/.build/demo-app" "$SB/demo-app"

  # Seed frozen upstream artifacts (paths relative to signals/, sourced from worked-loop)
  python3 - "$CASE" "$SB" "$REPO" <<'PYEOF'
import json, shutil, sys
from pathlib import Path
case_id, sb, repo = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
case = next(c for c in json.load(open(repo/"evals"/"cases.json"))["cases"] if c["id"] == case_id)
for seed in case["seeds"]:
    src = repo/"examples"/"worked-loop"/seed
    dst = sb/"demo-app"/"signals"/seed
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)
PYEOF

  # Run each prompt as a fresh headless agent, cwd = sandbox
  i=0
  for PROMPT in $(python3 -c "
import json
case=[c for c in json.load(open('$REPO/evals/cases.json'))['cases'] if c['id']=='$CASE'][0]
print('\n'.join(case['prompts']))"); do
    i=$((i+1))
    echo "  agent run $i: $PROMPT"
    ( cd "$SB" && claude -p "$(cat "repo/evals/$PROMPT")" \
        --model "$MODEL" --permission-mode bypassPermissions --max-turns "$MAX_TURNS" \
        --output-format json > "$OUT/$CASE-run$i.claude.json" 2> "$OUT/$CASE-run$i.err" )
  done

  # Grade
  if python3 "$REPO/evals/grade.py" --case "$CASE" --repo "$SB/repo" --app "$SB/demo-app" \
       > "$OUT/$CASE.grade.json" 2> "$OUT/$CASE.grade.err"; then
    verdict="PASS"
    rm -rf "$SB"
  else
    verdict="FAIL"
    overall=1
    echo "  sandbox kept for inspection: $SB"
  fi
  line="$(python3 -c "
import json
try:
    g=json.load(open('$OUT/$CASE.grade.json'))
    print(f\"$CASE: $verdict  hard {g['hard']}  soft {g['soft']}\")
except Exception as e:
    print(f'$CASE: $verdict  (grade output unreadable: {e})')")"
  echo "  $line"
  summary="$summary$line\n"
done

echo ""
echo "===== eval summary ($STAMP, model $MODEL) ====="
printf "%b" "$summary" | tee "$OUT/summary.txt"
# Aggregate spend/turn stats from claude's own output json
python3 - "$OUT" <<'PYEOF' || true
import json, sys
from pathlib import Path
tot_cost, tot_turns, n = 0.0, 0, 0
for f in sorted(Path(sys.argv[1]).glob("*.claude.json")):
    try:
        d = json.loads(f.read_text())
        tot_cost += float(d.get("total_cost_usd") or 0)
        tot_turns += int(d.get("num_turns") or 0)
        n += 1
    except Exception:
        pass
if n:
    print(f"agent runs: {n}, total turns: {tot_turns}, reported cost: ${tot_cost:.2f}")
PYEOF
echo "results: $OUT"
exit $overall
