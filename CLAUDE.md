# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Eleven Claude Code skills. The core loop turns a shipped git release into metric verdicts and, where warranted, an experiment design — `writing-release-notes` → `framing-metrics` → `measuring-impact` → `publishing-reports` (with `designing-experiments` branching off an INCONCLUSIVE readout or a risky pre-ship change), orchestrated by `running-ship-to-signal`. Around it: `usability-audit` (pre-ship readiness, `signals/ux-reports/`), `validating-event-instrumentation`, `experiment-documentation` (`signals/experiments/`), `announcing-release`, and `eval` (usability-audit report quality). Support pieces: `skills/knowledge/` (experimentation notes), `skills/report-assets/` (audit HTML renderer), `skills/signals-storage.md` + `skills/signals-storage/write_commit.py` (artifact destination contract). Skills communicate only through typed files on disk — release artifacts under `signals/releases/<release-id>/` at the root resolved per `skills/signals-storage.md` (repo-local, or the user's separate signals repo); `signals/tracking-plan.yaml` stays in the target code repo. No shared runtime state, no direct data access. See `README.md` for the pipeline diagram and `docs/DESIGN.md` for the fuller rationale and build history.

There is no application code here to build or deploy. The two things you can "run" are: a skill (by following its `SKILL.md` against a target repo) and the eval suite (`evals/run.sh`).

## Before changing a skill

1. **`spec/` is the contract, not the skill.** Every artifact shape (`shipped-changes.json`, `metric-proposals.yaml`, `data-request.yaml`, `baseline.md`/`readout.md`, `report.md`, `experiment-proposal.yaml`) is defined in `spec/*.md` with a golden example in `spec/examples/`. If a skill's behavior and a spec doc disagree, that's a bug in one of them — fix both together, and keep `spec/examples/` internally consistent (an event referenced anywhere in the examples must resolve in `spec/examples/tracking-plan.yaml` or appear as an explicit gap).
2. **Read `spec/readouts.md` before touching verdict logic.** The verdict enum is `MOVED | FLAT | INCONCLUSIVE | DATA GAP`, plus two documented non-verdict cases: a **level read** (no baseline exists at all — nothing to compare) and a **gap section** (never became a proposal). The boundary between "genuinely nothing to compare" (level read) and "a computed-but-unresolved comparison" (INCONCLUSIVE) is subtle and has bitten this project once already — see the divergence ledger in `docs/DESIGN.md`. When in doubt, if a comparison *was computed*, it needs a real verdict, not a level read.
3. **Run the eval suite after any skill edit**, not just the deterministic test suite. `python3 -m unittest discover tests` catches script regressions (`collect_changes.py`, `seed_tracking_plan.py`, `power_calc.py`, `stitch_gif.py`, `write_commit.py`, `spec/validate.py`) but says nothing about whether a fresh agent following the edited `SKILL.md` still produces correct artifacts — see Testing below.
4. **Never make a skill mention the fixture.** `examples/`, `demo-app`, `canned-data`, `chg-N`/`mp-N` ids, and the specific brewlog event names must not appear inside any `skills/*/SKILL.md`. The eval harness greps for this; a skill that leaks fixture specifics has overfit to its own test.

## Testing

```bash
python3 -m unittest discover tests -v      # deterministic: scripts + validator (free, run first; needs pip install pyyaml)
bash evals/run.sh                          # full model-in-the-loop suite (Claude executor, Gemini judge, ~30-60 min, a few $)
bash evals/run.sh s2-framing-metrics        # one case (cheaper); EVAL_MODEL=haiku for a cheaper smoke still
EVAL_RUNTIME=gemini bash evals/run.sh       # swap the executor — tests skill portability, not regression
bash examples/build_fixture.sh             # build the demo fixture sandbox at examples/.build/demo-app
python3 spec/validate.py <artifact>...     # schema-check any pipeline artifact
```

Eval results land in `evals/.results/<timestamp>/`; failed cases keep their sandbox on disk for inspection. The Gemini-executor E2E is known-divergent (documented in `evals/README.md`) — the per-stage Gemini cases are the portability gate; only the Claude E2E gates regressions. CI: the `skill-evals` GitHub Action (manual trigger, Actions tab) runs both suites; needs an `ANTHROPIC_API_KEY` repo secret.

Full details, including the cross-family judge and known strictness/leniency notes: `evals/README.md`. Each eval case builds a fresh fixture sandbox and grades **deterministically** against `evals/ground-truth.json` — no LLM judges anything that gates. A qualitative cross-family judge runs alongside (opposite model family from the executor) but is informational only; see `evals/judge-rubric.md`.

If you touch `evals/ground-truth.json` or `evals/grade.py`, first re-run against `examples/worked-loop/` (the frozen reference output) to confirm the grader still scores the known-correct answer as correct — that's the grader's own regression test, and there's a `mktemp` + `cp -R examples/worked-loop examples/.build/.../signals` one-liner for it in `evals/README.md`.

## Known open issues (real, not hypothetical — found via eval, not yet fixed)

- `skills/writing-release-notes/scripts/collect_changes.py` does not parse git rename descriptors (`{old => new}` paths) — a renamed file with content changes silently loses its diff excerpt. Harmless on the fixture (no renames); will bite on a real repo. Fix before the first real-repo run.
- `skills/designing-experiments/scripts/power_calc.py` raises raw `ZeroDivisionError`/`StatisticsError` tracebacks on `--mde-rel 0`, `--daily-eligible 0`, or `--alpha`/`--power` at the domain boundary, instead of a clean validation error. Low risk (sane CLI usage), not yet guarded.
- Claude Code's Write tool has a filename-based guard that misfires on pipeline artifacts literally named `report.md` or `*-brief.md` (it's meant to catch subagents dumping self-summaries). If you hit it while running a skill or the eval harness, write via a `Bash` heredoc instead — this is expected, documented in `examples/WALKTHROUGH.md`, and not a bug in this repo.

## Extraction / fork context

This repo was extracted from a personal content workbench and is designed to stand alone — nothing here depends on that other repo existing. The Phase 1 skills beyond the core loop were consolidated back in from a longer internal iteration of the same project, scrubbed and generalized (internal tooling, experiment docs, and eval run history stayed private); `experiment-documentation` is a generic rewrite, not a scrub. If you're picking this project back up after a while, `docs/DESIGN.md` has the full provenance, the architecture decisions and why they were made, and a table of every real defect this project's own eval suite has caught (what broke, whose fault it was, what changed) — read it before assuming a rough edge is unknown.
