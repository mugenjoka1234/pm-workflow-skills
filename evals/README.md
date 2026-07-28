# Evals

Model-in-the-loop evaluation for the six skills, graded **deterministically** — the demo fixture's canned data was designed so the correct outputs are known in advance (see `../examples/canned-data/README.md`'s designed-verdicts table). No LLM judge.

## How it works

Each case in `cases.json`:

1. builds a fresh brewlog fixture in a temp sandbox,
2. seeds the release dir with **frozen upstream artifacts** from `../examples/worked-loop/` (so a stage-3 failure can't be caused by a stage-1 quirk),
3. runs one fresh headless agent per prompt (`claude -p`, cwd = sandbox, `--permission-mode bypassPermissions` — confined to the throwaway sandbox),
4. grades the emitted artifacts against `ground-truth.json` (`grade.py`): schema validation via `spec/validate.py`, designed verdict multiset, numeric bands, pre-registration facts, and a from-formula recomputation of every power number.

Cases: `s1`–`s5` isolate each stage; `e2e-full-loop` drives the whole loop through the `running-ship-to-signal` state table with the agent playing both roles (grading then maps the agent's own metric names to ground-truth roles via their underlying events).

Checks are **hard** (fail the case) or **soft** (reported only — e.g. exact data-request column choices, which can legitimately vary).

## Running

```bash
bash evals/run.sh              # full suite
bash evals/run.sh s1-writing-release-notes   # one case
EVAL_MODEL=haiku bash evals/run.sh s1-writing-release-notes  # cheaper smoke
```

Requires the `claude` CLI (authenticated) and `pip install pyyaml`. Results land in `evals/.results/<timestamp>/` — per-run agent transcripts (`*.claude.json`), per-case grades (`*.grade.json`), and `summary.txt` with a cost/turn roll-up. Failed cases keep their sandbox on disk for inspection.

**Cost & time:** a full run is 7 agent invocations; expect roughly 30–60 minutes and a few dollars of usage at sonnet. Run the deterministic suite (`python3 -m unittest discover tests`) first — it's free and catches script regressions without spending a token.

In CI: the `skill-evals` workflow (manual trigger — Actions tab → skill-evals → Run workflow) runs the deterministic suite then the eval suite; needs an `ANTHROPIC_API_KEY` repo secret.

## Cross-model validation

Model separation lives in two places here, and it's worth being precise about which is which:

- **The validator is not a model.** `grade.py` scores against designed ground truth deterministically, so the executing model can never grade its own work — stronger independence than swapping in a second LLM as judge, for every check we currently make.
- **The executor is pluggable.** `EVAL_RUNTIME` picks which agent *follows* the skills. Running a second family answers a different question than re-running Claude: not "did this skill edit regress?" but "are these SKILL.mds model-portable, or do they secretly rely on the habits of the family that wrote them?" The eval prompts point at SKILL.md file paths directly (no Claude-specific skill discovery), so any file-reading, shell-running headless agent can execute them.

```bash
bash evals/run.sh                                   # Claude executor (default: sonnet)
EVAL_RUNTIME=gemini bash evals/run.sh               # Gemini executor (default: gemini-2.5-pro)
EVAL_RUNTIME=gemini EVAL_MODEL=gemini-2.5-flash bash evals/run.sh s1-writing-release-notes
```

Gemini runs need the `gemini` CLI (`npm i -g @google/gemini-cli`) with working auth — either `GEMINI_API_KEY` set, or an interactive `gemini` login once (check `~/.gemini/settings.json`'s `security.auth.selectedType` matches how you authenticate). The runner sets `GEMINI_CLI_TRUST_WORKSPACE=true` and `--approval-mode yolo` for the throwaway sandbox. Cost roll-up only aggregates for Claude runs (Gemini's headless output carries no usage JSON).

A sensible cadence: Claude-executor suite on every skill edit (regression), Gemini-executor suite before tagging a release (portability). Adding another runtime (Codex, an Ollama-backed CLI, etc.) is one `case` branch in `run.sh`'s `run_agent` — the contract is only "read files, write files, run shell, accept a prompt non-interactively."

### The cross-family judge (apply with one model, evaluate with the other)

The deterministic grader can't score qualitative quality — rationale depth, stakeholder readability, causal-caveat honesty. For those, `judge.py` has the **opposite family's model** review the executor's artifacts against `judge-rubric.md` (six dimensions, 1–5, evidence quotes required). `run.sh` runs it automatically after grading: Claude executes → Gemini judges, Gemini executes → Claude judges (`EVAL_JUDGE=off|claude|gemini` overrides). Judge scores are **informational** — they appear in the summary line and `<case>.judge.json` but never gate a case; a judge that's unavailable (no auth, no CLI) is skipped, not fatal. Standalone use against any artifact tree:

```bash
python3 evals/judge.py --app <dir-containing-signals/> --judge gemini
python3 evals/judge.py --app ... --judge claude --min-overall 3.5   # opt-in gating
```

Why judge scores stay advisory: an LLM judge measures taste with taste — useful signal, weak gate. The deterministic checks gate; the judge tells you *why* something that passed still reads weak (in its first outing it independently flagged the same rationale-depth weakness in a Gemini run that the deterministic E2E had surfaced structurally).

## Reading a failure

`grade.py` output lists every check with evidence. A **hard** failure means an agent following the SKILL.md as written produced an artifact that contradicts the fixture's designed truth — treat it like a failing test: either the skill edit regressed behavior, or the check encodes an assumption the skill legitimately changed (then update `ground-truth.json`/`grade.py` in the same commit, and say why).

## Known strictness

The `e2e-full-loop` case requires the agent to propose the d7-retention observational metric (that's what makes the designed INCONCLUSIVE → experiment-offer path fire). If this check fails on a **Claude** run, it's a signal `framing-metrics` stopped surfacing second-order metrics — a real regression, not eval noise.

## Cross-family E2E: known-divergent for Gemini

Empirical result (three independent `gemini-2.5-pro` E2E runs, 2026-07): Gemini passes **all five isolated stage cases** — including `s2`, which tests metric framing on the identical input — but consistently diverges inside the long E2E session: it frames different metrics (no second-order retention proposal, dupe fix framed as raw volume), and verdicts the no-baseline metric despite the level-read rule it follows correctly in the short `s3` session. The in-skill nudge and prompt hardening (read each SKILL.md from disk; no skill-activation tooling) did not change this. Interpretation: the skills are cross-family *executable*; long-session PM-judgment consistency is a model trait the docs can't fully bind.

Practical gating: use the **per-stage Gemini suite as the portability gate** (all green today) and treat the Gemini E2E as an informational probe — expect it to exit non-zero on the judgment checks. The Claude E2E remains the regression gate.
