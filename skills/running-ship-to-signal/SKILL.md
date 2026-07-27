---
name: running-ship-to-signal
description: Report where a release stands in the ship-to-signal loop and advance it exactly one stage. Use when the user says "run the ship-to-signal loop", "what's the next signal step", "where are we in the loop", "continue the loop", or points at a release directory and wants the pipeline advanced — including on a fresh repo where no stage has run yet.
---

# running-ship-to-signal

**Reads:** `signals/releases/<release-id>/` state only → **Writes:** nothing → **Gate:** halts at every GATE row in the state table; one stage per pass.

## Purpose

The five stage skills (`writing-release-notes`, `framing-metrics`, `measuring-impact`, `publishing-reports`, `designing-experiments`) each do one job and stop. Nothing tracks the loop as a whole — which artifacts exist, which stage comes next, where a human still needs to sign off. `running-ship-to-signal` is that thin layer: it never writes an artifact itself, never performs analysis, and never substitutes for a stage skill's own judgment. It reads file existence and `status:` fields, reports the state, and invokes exactly one stage skill (or halts, or asks) per pass.

## Inputs

- **Release dir** — `signals/releases/<release-id>/` in the target repo. If the user names a release-id, use that directory. Otherwise: if exactly one directory exists under `signals/releases/`, use it; if more than one exists, ask which release before doing anything else — never guess "the most recent" for this skill, since guessing wrong means reporting state for the wrong release entirely. If `signals/releases/` doesn't exist yet, or exists but is empty, that itself is the first state row below.

## Workflow

1. **Inspect the release dir.** List what's on disk. For each YAML/JSON artifact present, read its `status:` field(s) where the state table below depends on one (`data-request.yaml`'s `status`). Do not open `readout.md` for anything beyond the literal string `**VERDICT: INCONCLUSIVE**` and the presence/absence of an `experiments/` directory — this skill classifies state, it doesn't re-read or re-adjudicate content a stage skill already produced.

2. **Match the observed state to exactly one row below, top to bottom, and take the first match.** This is the complete state table — include it verbatim, it is not a summary:

| Observed state | Next action |
|---|---|
| no release dir | invoke writing-release-notes |
| shipped-changes.json present, no metric-proposals.yaml | GATE: confirm human reviewed notes → invoke framing-metrics |
| proposals present, any data-request `open` | HALT: list open requests + fulfillment protocol |
| requests fulfilled, no baseline.md | GATE → invoke measuring-impact (baseline) |
| baseline.md present, no readout.md | invoke measuring-impact (impact) |
| readout.md present, no report.md | GATE: human read readout → invoke publishing-reports |
| readout has INCONCLUSIVE and no experiments/ | offer designing-experiments |
| all present | report loop complete; summarize verdicts |

3. **Act on that one row, then stop.** Either:
   - **invoke `<stage>`** — hand off to that skill (with the release dir and any ids it needs) and let it run its own workflow and its own gate. Do not pre-empt its output or narrate what it will probably do.
   - **GATE** — state which artifact(s) the human needs to review, then ask and wait for explicit confirmation before invoking the named stage. A human saying something unrelated, or not answering, is not confirmation.
   - **HALT** — list every `data-request.yaml` still `status: open` (id, what it needs, which proposal it blocks), point at the fulfillment protocol (`spec/data-request.md#fulfillment-protocol`), and stop. This is not a request for a decision — it's waiting on external fulfillment. Nothing to invoke until at least one request flips to `fulfilled`.
   - **offer** — tell the human which metric came back INCONCLUSIVE and what `designing-experiments` would do with it, then ask whether to run it. Unlike a GATE row this is optional forward progress, not a review checkpoint on work already done — a "not now" is a valid answer and ends this pass with the loop still considered complete-enough to report on.
   - **report loop complete** — summarize every metric's final verdict (or level read, or DATA GAP) in one line each, plus whether an experiment was designed for any INCONCLUSIVE one. Nothing left to invoke.

## Hard rules

- **Never skip a GATE row.** At a GATE, ask and wait for the human's explicit go-ahead before invoking the named stage — do not invoke it "to save a round trip" and summarize afterward.
- **Never invoke two stages in one pass.** One state match, one action, then stop — even if the action you just took would obviously produce a state that matches a later row. The next row gets its own pass, so a GATE two rows down never gets silently skipped.
- **State detection is by file existence and `status:` fields only** — never by assuming what a prior session did, what a human "probably already reviewed," or what a stage skill "would have written" if invoked. If a file isn't on disk, treat it as not done, regardless of what any chat history claims happened.

## Gate

Every row marked GATE in the table above. The HALT row and the "offer" row are not GATE rows and follow the semantics described for them in step 3, not the GATE ask-and-wait rule.
