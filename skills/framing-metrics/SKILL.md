---
name: framing-metrics
description: Propose per-change metrics, guardrails, and data requests for a release — stage 2 of the ship-to-signal loop. Use when the user asks what to measure for a shipped change, feature, or release ("propose metrics", "what should we track", "how will we know if this worked"); when a shipped-changes.json exists and has no metric-proposals.yaml yet; or when a repo needs a tracking plan seeded from the analytics calls in its source.
---

# framing-metrics

**Reads:** `shipped-changes.json` + `signals/tracking-plan.yaml` → **Writes:** `metric-proposals.yaml` + `data-requests/dr-*.yaml` → **Gate:** human approves/edits/strikes proposals before any data is requested.

## Purpose

Turn "what shipped" into "what to measure." For each change in `shipped-changes.json`, decide whether an instrumented event can actually answer whether it worked, and if so, propose a primary metric, its guardrails, and the direction it's expected to move — reasoned and written down before any data is pulled. This is stage 2 of the ship-to-signal loop; `measuring-impact` reads what this skill produces.

## Inputs

- **Release dir** — a `signals/releases/<release-id>/` directory (inside the target repo) containing `shipped-changes.json` (produced by `writing-release-notes`). If the user names a release-id, use that directory; otherwise use the most recently modified one under `signals/releases/`.
- **`signals/tracking-plan.yaml`** in the target repo — the registry of `active` / `deprecated` / `proposed` events a metric can legally be built on.
  - **If it's missing**, run `python3 <skill-dir>/scripts/seed_tracking_plan.py --repo <target-repo>`, write its stdout to `<target-repo>/signals/tracking-plan.yaml`, and **STOP** — tell the user a starter plan was generated from a source scan (event names may be noisy; every event lands with `status: proposed`, a guess) and needs their review before you proceed. Do not treat an unreviewed seed as ground truth for the workflow below; wait for the user to confirm it (edits welcome) before continuing.
- **Optional product-context doc** — if the user names one (a PRD, a strategy doc), read it and let it sharpen `rationale` / `segment`. Don't require it; nothing below depends on it existing.

Locate this skill's own script and the shared specs relative to this file: `scripts/seed_tracking_plan.py` sits next to this `SKILL.md`; the artifact specs and validator live two directories up, at `../../spec/metric-proposals.md`, `../../spec/data-request.md`, and `../../spec/validate.py`.

## Workflow

Work through `shipped-changes.json`'s `changes[]` one at a time.

1. **Decide measurability.** Does an event with `status: active` in `tracking-plan.yaml` exist whose semantics actually cover this change's user-visible effect? Start from the change's own `events_touched[]` — `registered: true` there means the name is in the plan — but also check the plan's `status` for that event: `deprecated` or `proposed` is measurement-unsafe even when `registered` is `true` (don't build a metric on an event that's going away or was never confirmed live). If no covering active event exists, skip to step 3. Otherwise, continue to step 2.

2. **Draft the proposal.** For a change that passed step 1:
   - **Primary metric**: a `name`, a plain-language `definition` precise enough for someone else to compute from raw events without seeing the code, and the `event` it's built on.
   - **Second-order proposal, for brand-new capabilities**: adoption tells you whether a new capability gets used, not whether it changes anything. When a change introduces a capability that didn't exist before, draft a second proposal for its most plausible downstream effect (retention, repeat usage, completion of an adjacent flow) alongside the adoption read — the two-per-change ceiling exists precisely for this pairing. If users self-select into the capability, say so in the `rationale`: the read is observational, and `designing-experiments` is the resolution path if it comes back unresolved. Skip the second proposal only when no plausible downstream effect exists, and say why in the adoption proposal's rationale — an adoption-only frame chosen silently is how a team ships a feature and never learns whether it mattered.
   - **Guardrails** (typically 1–2): metrics that would catch this change silently breaking something else. Each must name a specific failure mode tied to *this* change's actual mechanism (e.g. "removing a signup step could let through lower-intent signups that never activate") — never a generic "make sure nothing broke" placeholder. Zero guardrails is acceptable only when the proposal itself is an observational/correlational read rather than a shipped behavior change — say so explicitly in `rationale` if you leave the list empty.
   - **`expected_direction`**: reasoned from the change's stated intent — what problem was it trying to solve, and which way would solving it move the metric? Set it and write it down *before* looking at any data: `up`, `down`, `not_down`, or `not_up`. If you catch yourself wanting to peek at a number before deciding, that's the sign you're about to break pre-registration — don't.
   - **`window`**: compute `ship` = `shipped-changes.json`'s `window.end`. `baseline` = the 30 days ending the day before `ship` (`ship - 30` through `ship - 1`). `post` = the day after `ship` through `min(today, ship + 25 days)` (`ship + 1` through that bound). Every proposal in one release shares the same two windows — compute them once, reuse them.
   - **`segment`**: the population this applies to (e.g. `all_users`, `all_visitors`, a named cohort).
   - **`rationale`**: prose a PM peer could push back on — why this metric, why this direction, why these guardrails (or why none).

3. **Or log a gap.** If step 1 found no covering active event — the event is missing entirely, `registered: false`, or its plan `status` is `deprecated`/`proposed` — do not propose a metric on it, full stop. Add a `gaps[]` entry instead: `change_id` plus a `note` naming exactly what's missing (the event name and its current `registered`/`status` value) and what would unblock it (register it, backfill data, wait for it to go active). Never force a metric onto an unregistered or unsafe event just to keep the proposal count up.

4. **Write `metric-proposals.yaml` and its data requests.** Once every change has been through steps 1–3, write `<release-dir>/metric-proposals.yaml` per `../../spec/metric-proposals.md`: `spec_version: 1`, `release_id`, every drafted proposal under `proposals[]` (ids `mp-1`, `mp-2`, ... in the order you drafted them — a change may contribute up to two consecutive ids, never a gap in numbering), every logged gap under `gaps[]`.

   Then, for each distinct dataset a proposal's primary metric or guardrails need, write one `<release-dir>/data-requests/dr-N.yaml` per `../../spec/data-request.md`, ids sequential across the whole release in the order each distinct dataset is first needed:
   - `grain`: match the metric's natural cadence (daily for a daily rate, weekly for a weekly-active measure) — no finer than the comparison actually needs.
   - `columns`: the smallest set of plain aggregate columns (typically a date/period column plus the numerator/denominator counts behind the metric) that let someone with warehouse access but no view of the code compute it — never raw per-event rows, never a column you can't justify.
   - `window`: spans both the baseline and post windows from step 2.
   - `comparison: baseline_vs_post`, `status: open`.
   - If a guardrail needs the exact same events/grain/columns/window that another proposal already requested, don't file a duplicate — reference that existing `dr-N` in this proposal's `data_requests` too. A `data-request.yaml`'s own `proposal_id` names whichever proposal needed it first; a proposal's `data_requests` list may point at a request it doesn't "own."

5. **Validate.** Run `python3 ../../spec/validate.py` against `metric-proposals.yaml` and every `data-requests/dr-*.yaml` you wrote. Fix and re-run until every file passes clean — a validation failure means the file doesn't match the schema you just read, not something to wave through.

6. **Present the gate summary.** One line per proposal (`change_id → primary metric, expected direction`) and one line per gap (`change_id → what's missing`). Then stop per the Gate below.

## Hard rules

- `expected_direction` is set from reasoning about the change's intent, never by looking at any data first — pre-register it, then never revise it after seeing numbers.
- At most 2 proposals per change; prefer the smallest metric set that actually answers "did this work."
- Every guardrail names a plausible, mechanism-specific failure mode — never boilerplate.
- Every data request must be fulfillable by someone who cannot see the code — plain columns, no shorthand that only makes sense with the diff in hand.
- Never propose a metric on an unregistered event, or one whose tracking-plan `status` isn't `active` — write a `gaps[]` entry instead.

## Gate

STOP. The user approves/edits/strikes proposals before any data is requested.
