# Measurement readiness — Step 0.4 detail

Referenced from `SKILL.md`'s Step 0. Only meaningful once 0.3 (`state-discovery.md`) has found a real cohort — otherwise skip straight to gap articulation; there's nothing to check readiness on yet.

Four questions, in order. Each "no" is a specific, named gap in the doc — not a reason to stop documenting, and never something to paper over with a guess.

## 1. Is a decision metric even named?

Check, in order:

1. Step 0.1.5's findings (`feature-context-discovery.md`) — a PRD, knowledge-base page, or experiment registration may already define one; if its events are live, that outranks everything below.
2. The existing doc, if any.
3. `signals/releases/*/metric-proposals.yaml` in the resolved signals location.
4. Ask the user directly.

If none of the four turns up anything, that's the gap.

## 2. Is it stated precisely enough to compute?

A decision metric is normally sourced from Step 0.1.5's findings or an existing `metric-proposals.yaml` entry, not written from scratch here. If either exists, use its name/definition/event as this doc's metric statement — don't restate it more vaguely than the source.

If neither exists yet, **invoke `framing-metrics`** (if present in this skill set) rather than freehanding a metric from whatever event happens to be available. Numerator, denominator, shape, reach-vs-depth, and unit of analysis are that skill's construction discipline, and it is the source of truth for it. Only state a metric directly in this doc — in the same explicit form ("distinct accounts with ≥1 `report_requested` event ÷ distinct accounts in the cohort, as a percentage", never a bare event name like "requested a report") — when `framing-metrics` genuinely isn't applicable (e.g. no `signals/releases/` structure exists for this project at all), and say so explicitly when that's the reason.

Guardrails get the same treatment: named, precisely stated, with the direction that counts as harm. A doc with a decision metric but no guardrail is not ready.

## 3. Is it validated as actually firing?

Don't trust a tracking plan's `status` field on its own say-so. If an instrumentation-validation skill or tool is available, use it for a real check (code + live data); its verdict is its output — restate it plainly and decide what it means for next steps (proceed to baseline, or log a gap), without recomputing or reinterpreting the check itself. If no such tool is available, say what was actually checked (e.g. "event call site read in source on <date>; live firing not verified") rather than implying a check that didn't happen.

**Never describe an unvalidated or partially-working event as "partially instrumented"** or any other coverage-amount phrasing. Either it hasn't been checked yet, or it has been checked and the finding is a specific, named gap (e.g. "the new/default code path has zero tracking calls, per a source read on <date>"). Same anti-fabrication discipline as metric names: state exactly what was found.

## 4. Is there a real baseline and real data?

- If results already exist (experiment platform export, analyst report, dashboard, a summary the user pastes), pull baseline and current values from there, cited.
- If the experiment is designed but not yet run, the baseline comes from pre-period data for the same population — or is an explicit gap ("no baseline measured yet; needed before launch to size the test").
- Aggregate values only in the doc: rates, counts, deltas, p-values. Never raw per-user rows.

## When the target metric needs more time than exists

If the real target needs more elapsed time than is available (a monthly-frequency metric checked days after ship; a retention window checked before it closes), say so directly: name the real target, why it isn't computable yet, the date it becomes available, and use a near-term proxy in the meantime — labeled as a proxy, with its relationship to the target stated. Never let the proxy quietly stand in as the target, and never force a premature read on the real metric just because some post-ship data exists.
