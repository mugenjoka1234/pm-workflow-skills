---
name: running-ship-to-signal
description: Report where a release stands in the ship-to-signal loop and advance it exactly one stage. Use when the user says "run the ship-to-signal loop", "what's the next signal step", "where are we in the loop", "continue the loop", or points at a release directory and wants the pipeline advanced — including on a fresh repo where no stage has run yet.
---

# running-ship-to-signal

**Reads:** `signals/releases/<release-id>/` — file existence, `status:`/`risk_flag`/`risk_reason` fields, and (only for the loop-complete summary and the risk-flag echo) each metric's own `**VERDICT:**`/level-read line and a proposal's `risk_reason`, quoted rather than re-analyzed → **Writes:** nothing → **Gate:** halts at every GATE row in the state table; one stage per pass.

## Purpose

The five stage skills (`writing-release-notes`, `framing-metrics`, `measuring-impact`, `publishing-reports`, `designing-experiments`) each do one job and stop. Nothing tracks the loop as a whole — which artifacts exist, which stage comes next, where a human still needs to sign off. `running-ship-to-signal` is that thin layer: it never writes an artifact itself, never performs analysis, and never substitutes for a stage skill's own judgment. It reads file existence and `status:` fields (plus the handful of already-computed text values named above, quoted verbatim), reports the state, and invokes exactly one stage skill (or halts, or asks) per pass. "Exactly one stage" describes what this skill hands off to, not a promise that a full artifact lands in the same turn — the invoked stage skill runs its own workflow at its own pace, which may start with it asking the user something before it can produce anything (e.g. `writing-release-notes` asking for a date range when the target repo has no tags) — this skill's own job ends the moment the handoff happens.

## Inputs

- **Release dir** — `signals/releases/<release-id>/`, at whichever root `writing-release-notes` resolved per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md` — artifacts live either repo-local under `signals/` in the target repo, or in a separate signals repo the user set up; the destination is resolved per that contract, never assumed or hardcoded. This skill inspects whichever root it's actually at; it never re-resolves this itself. If the user names a release-id, use that directory. Otherwise: if exactly one directory exists under `signals/releases/`, use it; if more than one exists, ask which release before doing anything else — never guess "the most recent" for this skill, since guessing wrong means reporting state for the wrong release entirely. If `signals/releases/` doesn't exist yet, or exists but is empty, that itself is the first state row below.

## Workflow

1. **Inspect the release dir.** List what's on disk. For each YAML/JSON artifact present, read its `status:` field(s) where the state table below depends on one (`data-request.yaml`'s `status`), and `metric-proposals.yaml`'s `proposals[].risk_flag`/`risk_reason` where present. Also note whether `announcement-pre-release.md`/`announcement-launch.md` exist — the side-offer below depends on their presence, not on any state-table row. Do not open `readout.md` for anything beyond the literal string `**VERDICT: INCONCLUSIVE**` and the presence/absence of an `experiments/` directory — this skill classifies state, it doesn't re-read or re-adjudicate content a stage skill already produced.

2. **Match the observed state to exactly one row below, top to bottom, and take the first match** — with one exception: if the matched row is an "offer" row and the human declines it, keep matching further down the table in the same pass for a real action to take (see the offer bullet in step 3) rather than ending the pass having done nothing. This is the complete state table — include it verbatim, it is not a summary:

| Observed state | Next action |
|---|---|
| no release dir | invoke writing-release-notes |
| shipped-changes.json present, no metric-proposals.yaml | GATE: confirm human reviewed notes → invoke framing-metrics |
| proposals present, any proposal has `risk_flag: true`, no experiments/ | offer designing-experiments |
| proposals present, any data-request `open` | HALT: list open requests + fulfillment protocol |
| requests fulfilled, no baseline.md | GATE → invoke measuring-impact (baseline) |
| baseline.md present, no readout.md | invoke measuring-impact (impact) |
| readout.md present, no report.md | GATE: human read readout → invoke publishing-reports |
| readout has INCONCLUSIVE and no experiments/ | offer designing-experiments |
| all present | report loop complete; summarize verdicts |

3. **Act on that one row, then stop.** Either:
   - **invoke `<stage>`** — hand off to that skill (with the release dir and any ids it needs) and let it run its own workflow and its own gate. Do not pre-empt its output or narrate what it will probably do.
   - **GATE** — state which artifact(s) the human needs to review, then ask and wait for explicit confirmation before invoking the named stage. A human saying something unrelated, or not answering, is not confirmation.
   - **HALT** — list every `data-request.yaml` still `status: open` (id, what it needs, which proposal it blocks), point at the fulfillment protocol (`${CLAUDE_PLUGIN_ROOT}/spec/data-request.md#fulfillment-protocol`), and stop. This is not a request for a decision — it's waiting on external fulfillment. Nothing to invoke until at least one request flips to `fulfilled`.
   - **offer** — tell the human what triggered the offer (either which metric came back INCONCLUSIVE, or which proposal is `risk_flag`-ged and why — see the risk-flag echo rule below) and what `designing-experiments` would do with it, then ask whether to run it.
     - **Yes** — that's this pass's one action: hand off exactly as an `invoke` row would, then stop.
     - **Not now** — this does *not* end the pass. The condition that triggered the offer (an unresolved INCONCLUSIVE, or a `risk_flag: true` proposal with no `experiments/` yet) won't clear on its own, so if a decline simply stopped here, every future pass would match this same offer row first, top-to-bottom, before ever reaching the real work below it (fulfillment, baseline, readout, report) — the loop would be stuck behind an "optional" offer forever, which defeats the point of calling it optional. Instead, keep matching further down the table in this same pass and act on the first row below the offer that actually applies. The offer itself still reappears on every later pass where its trigger still holds — that part is unchanged and by design, so the human keeps seeing the option until they act on it or the condition clears — but a decline no longer prevents anything else in the table from being evaluated in the meantime. This counts as one "offer" plus at most one further action in the same pass, not two stage invocations, so it doesn't conflict with the "never invoke two stages in one pass" hard rule below.
   - **report loop complete** — summarize every metric's final verdict (or level read, or DATA GAP) in one line each, plus whether an experiment was designed for any INCONCLUSIVE one. Name which storage mode is active for this release dir (repo-local under `signals/`, or the separate signals repo the user set up, per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md`) and state the resolved destination explicitly — this skill writes nothing itself, but that's now genuinely ambiguous to a reader without saying so. Nothing left to invoke.

**Risk-flag echo.** If any proposal in `metric-proposals.yaml` carries `risk_flag: true`, quote its `risk_reason` inline in this pass's response — for every GATE row and for the risk-flag offer row above, whenever that row's action touches the release the flagged proposal belongs to. This is read the same mechanical way `data-request.yaml`'s `status` already is (step 1) — quoted verbatim, never interpreted; it is not a new judgment call. The point: a human confirming the GATE right before `measuring-impact` spends real data-request query cost sees the reason in the response itself, not only in a file they may not reopen. Discretion stays with the human — this rule surfaces the information, it does not add a new hard stop or require an explicit acknowledgment beyond the GATE/offer confirmation that row already asks for.

**Announcement side-offer.** Independent of whichever row matched above, check two more conditions every pass: (1) `shipped-changes.json` present and no `announcement-pre-release.md` yet; (2) `metric-proposals.yaml` present and no `announcement-launch.md` yet. If either is true, append a note to this pass's response: "Separately: no {pre-release/launch} announcement exists yet for this release — want one? (optional, doesn't block anything above)." This is not a state-table row and never competes with the row that matched — it's checked in addition, not instead. If the human says yes, that's a separate follow-up invocation of `announcing-release`, never folded into the current pass (the "never invoke two stages in one pass" rule below still applies). A "not now" is fine; the note reappears on future passes until the condition goes false, exactly like the offers above — but because it isn't a table row, it can never block or be blocked by anything the table itself is doing.

## Hard rules

- **Never skip a GATE row.** At a GATE, ask and wait for the human's explicit go-ahead before invoking the named stage — do not invoke it "to save a round trip" and summarize afterward.
- **Never invoke two stages in one pass.** One state match, one action, then stop — even if the action you just took would obviously produce a state that matches a later row. The next row gets its own pass, so a GATE two rows down never gets silently skipped. The one exception is a declined offer (see step 3): declining isn't itself a stage invocation, so matching further down the table afterward for one real action still adds up to at most one stage invocation for the pass, not two.
- **State detection is primarily by file existence and `status:` fields** — never by assuming what a prior session did, what a human "probably already reviewed," or what a stage skill "would have written" if invoked. If a file isn't on disk, treat it as not done, regardless of what any chat history claims happened. The loop-complete summary and the risk-flag echo are the two narrow, named exceptions that quote a metric's `**VERDICT:**`/level-read line or a proposal's `risk_reason` verbatim (see the header line above) — even there, the text is relayed exactly as written, never interpreted or re-adjudicated.

## Gate

Every row marked GATE in the table above. The HALT row and the "offer" row are not GATE rows and follow the semantics described for them in step 3, not the GATE ask-and-wait rule.
