#!/bin/bash
# Headless eval runner for the ship-to-signal skills.
# Usage: evals/run.sh [case-id|all]
# Env: EVAL_RUNTIME=claude|gemini (executor agent), EVAL_MODEL, EVAL_MAX_TURNS=100, EVAL_OUT=dir
# Each case: fresh fixture sandbox -> seed frozen upstream artifacts -> one headless agent per prompt -> deterministic grade.
# The grader is model-free; EVAL_RUNTIME picks which model FOLLOWS the skills, so a second
# family (gemini) is a portability + independence check on the same ground truth.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
RUNTIME="${EVAL_RUNTIME:-claude}"
MAX_TURNS="${EVAL_MAX_TURNS:-100}"
WANT="${1:-all}"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="${EVAL_OUT:-$REPO/evals/.results/$STAMP}"
mkdir -p "$OUT"

case "$RUNTIME" in
  claude)
    MODEL="${EVAL_MODEL:-sonnet}"
    command -v claude >/dev/null || { echo "claude CLI not found (npm i -g @anthropic-ai/claude-code)"; exit 2; }
    ;;
  gemini)
    MODEL="${EVAL_MODEL:-gemini-2.5-pro}"
    command -v gemini >/dev/null || { echo "gemini CLI not found (npm i -g @google/gemini-cli)"; exit 2; }
    # Auth: GEMINI_API_KEY if set; otherwise Vertex via gcloud ADC — derive the
    # project when unset, and default the location to 'global' (regional
    # endpoints 404 for some models/projects).
    if [ -z "${GEMINI_API_KEY:-}" ]; then
      export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
      # Deliberately pin the global endpoint, ignoring any ambient regional
      # GOOGLE_CLOUD_LOCATION: regional endpoints 404 for some model ids, and a
      # shell-profile region silently poisoning eval runs is exactly the kind of
      # failure that's miserable to attribute. EVAL_GEMINI_LOCATION overrides.
      export GOOGLE_CLOUD_LOCATION="${EVAL_GEMINI_LOCATION:-global}"
      export GOOGLE_GENAI_USE_VERTEXAI=true
      [ -n "$GOOGLE_CLOUD_PROJECT" ] || { echo "gemini/Vertex auth needs GOOGLE_CLOUD_PROJECT (or gcloud config, or set GEMINI_API_KEY)"; exit 2; }
    fi
    ;;
  *) echo "unknown EVAL_RUNTIME '$RUNTIME' (supported: claude, gemini)"; exit 2 ;;
esac
python3 -c "import yaml" 2>/dev/null || { echo "PyYAML missing (pip install pyyaml)"; exit 2; }

run_agent() {  # $1 = prompt file (abs), $2 = stdout capture, $3 = stderr capture; cwd = sandbox
  case "$RUNTIME" in
    claude)
      claude -p "$(cat "$1")" --model "$MODEL" --permission-mode bypassPermissions \
        --max-turns "$MAX_TURNS" --output-format json > "$2" 2> "$3" ;;
    gemini)
      GEMINI_CLI_TRUST_WORKSPACE=true gemini -m "$MODEL" --approval-mode yolo \
        -p "$(cat "$1")" > "$2" 2> "$3" ;;
  esac
}

CASE_IDS="$(python3 -c "
import json,sys
cases=json.load(open('$REPO/evals/cases.json'))['cases']
print('\n'.join(c['id'] for c in cases))")"

overall=0
summary=""
for CASE in $CASE_IDS; do
  if [ "$WANT" != "all" ] && [ "$WANT" != "$CASE" ]; then continue; fi
  echo "=== $CASE (runtime: $RUNTIME, model: $MODEL) ==="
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
    ( cd "$SB" && run_agent "$SB/repo/evals/$PROMPT" \
        "$OUT/$CASE-run$i.$RUNTIME.json" "$OUT/$CASE-run$i.err" )
  done

  # Grade (deterministic, gates the case)
  if python3 "$REPO/evals/grade.py" --case "$CASE" --repo "$SB/repo" --app "$SB/demo-app" \
       > "$OUT/$CASE.grade.json" 2> "$OUT/$CASE.grade.err"; then
    verdict="PASS"
  else
    verdict="FAIL"
    overall=1
  fi

  # Cross-family judge (qualitative, informational — the OTHER family's model
  # evaluates what the executor produced; deterministic grading is unaffected)
  JUDGE="${EVAL_JUDGE:-auto}"
  if [ "$JUDGE" = "auto" ]; then
    if [ "$RUNTIME" = "claude" ]; then JUDGE="gemini"; else JUDGE="claude"; fi
  fi
  if [ "$JUDGE" != "off" ]; then
    echo "  judge: $JUDGE (informational)"
    python3 "$REPO/evals/judge.py" --app "$SB/demo-app" --judge "$JUDGE" \
      --out "$OUT/$CASE.judge.json" > /dev/null 2> "$OUT/$CASE.judge.err" || true
  fi

  if [ "$verdict" = "PASS" ]; then
    rm -rf "$SB"
  else
    echo "  sandbox kept for inspection: $SB"
  fi
  line="$(python3 -c "
import json
try:
    g=json.load(open('$OUT/$CASE.grade.json'))
    line=f\"$CASE: $verdict  hard {g['hard']}  soft {g['soft']}\"
except Exception as e:
    line=f'$CASE: $verdict  (grade output unreadable: {e})'
try:
    j=json.load(open('$OUT/$CASE.judge.json'))
    if j.get('status')=='ok': line+=f\"  judge({j['judge']}): {j['scores'].get('overall','?')}/5\"
except Exception: pass
print(line)")"
  echo "  $line"
  summary="$summary$line\n"
done

echo ""
echo "===== eval summary ($STAMP, runtime $RUNTIME, model $MODEL) ====="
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
