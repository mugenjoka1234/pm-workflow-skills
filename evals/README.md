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

## Reading a failure

`grade.py` output lists every check with evidence. A **hard** failure means an agent following the SKILL.md as written produced an artifact that contradicts the fixture's designed truth — treat it like a failing test: either the skill edit regressed behavior, or the check encodes an assumption the skill legitimately changed (then update `ground-truth.json`/`grade.py` in the same commit, and say why).

## Known strictness

The `e2e-full-loop` case requires the agent to propose the d7-retention observational metric (that's what makes the designed INCONCLUSIVE → experiment-offer path fire). Every blind run so far has proposed it unprompted; if this check starts failing, it's a signal `framing-metrics` stopped surfacing second-order metrics — a real regression, not eval noise.
