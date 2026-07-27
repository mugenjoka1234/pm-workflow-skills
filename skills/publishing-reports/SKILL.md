---
name: publishing-reports
description: Compile a release's readout into one distributable stakeholder report — stage 4 of the ship-to-signal loop. Use when the user wants a ship report, launch update, performance write-up, or stakeholder summary of how a release or feature performed ("write the ship report", "share the update with the team", "how did the launch do?"), and a readout.md already exists for the release.
---

# publishing-reports

**Reads:** `readout.md` + `metric-proposals.yaml` + `shipped-changes.json` → **Writes:** `report.md` only → **Gate:** the human sends it; this skill never publishes anywhere.

## Purpose

Turn what `measuring-impact` measured into something a reader who won't open any sibling artifact can act on: what shipped, what was expected, what actually happened, and what to do next. This is stage 4 of the ship-to-signal loop — it reads `readout.md` (and the artifacts behind it) and writes nothing but `report.md`. It never re-measures, re-adjudicates, or sends anything; it is a compiler, not an analyst.

## Inputs

- **Release dir** — a `signals/releases/<release-id>/` directory containing `shipped-changes.json` (from `writing-release-notes`), `metric-proposals.yaml` (from `framing-metrics`), and `readout.md` (from `measuring-impact`). If the user names a release-id, use that directory; otherwise the most recently modified one under `signals/releases/`.
- **`signals/report-voice.md`**, one level up from `releases/` in the same project, if present — a tone override. Its guidance may only reshape word choice and phrasing; see Hard rules for what it may never touch. If absent, default to a professional-concise tone.
- Everything else already sitting in the release dir (`baseline.md`, `data-requests/dr-*.yaml`, `data/dr-*.csv`/`.meta.yaml`, any `experiment-proposal.yaml`) is read only far enough to link it in the Appendix — not reprocessed.

Locate the shared specs relative to this file: `../../spec/report.md` (the exact output format), `../../spec/readouts.md` (the verdict/level-read shapes this skill consumes), `../../spec/metric-proposals.md`, `../../spec/shipped-changes.md`, `../../spec/validate.py`.

## Workflow

1. **Read the inputs.** `shipped-changes.json`, `metric-proposals.yaml`, `readout.md`, and `report-voice.md` if it exists.

2. **Build the Expected vs observed rows.** For every `## <metric>` section in `readout.md` — whether it traces to a proposal in `metric-proposals.yaml` (`mp-*`) or to a `gaps[]` entry that never became one — add one row:
   - **Change**: the `change_id` the section traces back to.
   - **Metric**: the section's own `## ` heading.
   - **Expected**: copied verbatim — a proposal's `expected_direction`, or, for a gap section, whatever the section's own `Pre-registered direction:` line names in its first slot (e.g. `none registered`).
   - **Verdict**: copied verbatim from the section's `**VERDICT: ...**` line. If the section has no VERDICT line at all — a level read against no baseline, the "no verdict" case in `../../spec/readouts.md` — do not invent one. Check the section for an explicit `Downstream:` sentence telling this skill exactly how to render the row, and follow it verbatim, both cells. If a section has neither a VERDICT line nor a `Downstream:` sentence, render the verdict cell as a short, plain restatement of what the section actually reported — never blank, and never a guessed MOVED/FLAT/INCONCLUSIVE/DATA GAP standing in for one that was never computed.

3. **Derive Next actions from the verdicts just tabulated**, one bullet per triggering row, reusing language and specifics the readout section already wrote (its own Causal note, its own recommendation) rather than composing a new rationale:
   - **INCONCLUSIVE** → an experiment proposal: hand the metric to `designing-experiments`, naming whatever design the section's Causal note already recommends.
   - **DATA GAP** → an instrumentation task: register the missing event (name it) per whatever the section's Causal note already says needs fixing.
   - **MOVED, but its `Pre-registered direction:` line says "not met"** (moved, the wrong way) → an investigate action naming the metric and the direction it actually moved.
   - Every other row (FLAT, a MOVED that met, or a level read with no verdict) produces no automatic bullet — add one only if the readout section's own text explicitly calls for a follow-up.

4. **Write Exec summary**: at most 5 bullets, leading with verdicts, not activity — state outcomes directly ("X moved from A to B", "Y is inconclusive"), never open with "we shipped N changes." Order: MOVED rows that met their pre-registered direction first, then INCONCLUSIVE or MOVED-not-met rows, then level reads, then DATA GAP rows. If more rows exist than 5 bullets can hold, keep every MOVED and INCONCLUSIVE row and fold the remainder into one closing bullet rather than dropping any row silently.

5. **Write What shipped**: a short human summary of every entry in `shipped-changes.json`'s `changes[]` (id, one-line summary, type) plus a one-line mention of anything in `excluded.low_signal_commits`. Drawn only from `shipped-changes.json`/`release-notes.md` — restatement, not new analysis.

6. **Write the Expected vs observed table** (step 2's rows) per `../../spec/report.md`: columns Change / Metric / Expected / Verdict, one row per section.

7. **Write Next actions** (step 3's bullets).

8. **Write Appendix**: a link to every sibling artifact in the release dir — `release-notes.md`, `shipped-changes.json`, `metric-proposals.yaml`, each `data-requests/dr-*.yaml` alongside its `data/dr-*.csv` + `data/dr-*.meta.yaml`, `baseline.md`, `readout.md`, the project's `tracking-plan.yaml` (one level up, in `signals/`), and any `experiment-proposal.yaml` already sitting in the release dir. Every artifact present gets a link; nothing gets skipped for brevity.

9. **Apply voice, last.** If `report-voice.md` is present, use it to adjust word choice and phrasing across the sections just drafted — never to add, remove, or reorder a row, bullet, number, or verdict word.

10. **Write `<release-dir>/report.md`** per `../../spec/report.md`.

11. **Validate**: `python3 ../../spec/validate.py <release-dir>/report.md`. Fix and re-run until clean.

12. **Present the gate summary** — one line per Exec-summary bullet — then stop per the Gate below.

## Hard rules

- No number appears in `report.md` that isn't already in `readout.md` — this skill performs zero fresh analysis; every figure is copied, never recomputed, re-derived, or re-rounded.
- Verdicts, and level-read phrasing, are copied verbatim from `readout.md` — never re-adjudicated, softened, or upgraded. A report-stage MOVED for something `readout.md` called INCONCLUSIVE is a bug, not an editorial choice.
- This skill's only write is `report.md`, to disk. It never posts, emails, uploads, or otherwise transmits the file anywhere — publishing to Slack, email, or a wiki is the human's action, taken after the gate below, not this skill's job.

## Gate

STOP. The human sends it.
