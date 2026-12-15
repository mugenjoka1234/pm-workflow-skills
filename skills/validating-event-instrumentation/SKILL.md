---
name: validating-event-instrumentation
description: Confirm whether analytics events actually fire — in code, and live in the warehouse — before trusting a tracking-plan.yaml claim or building a metric on an event. Use when the user asks to check/validate/confirm whether an event is firing, asks why a metric shows no or flat data, suspects instrumentation is broken, wants tracking-plan.yaml's active/deprecated/proposed statuses checked against reality, or names an experiment and wants its real results pulled. Also invoked as an optional enrichment from framing-metrics' "Decide measurability" step — never re-derive this skill's logic inline there, point here instead.
---

# validating-event-instrumentation

**Reads:** an event name (or "check everything"), a target repo, optionally an experiment ID and a date window → **Produces:** a per-event static/live status report, with every unknown stated as a named gap, never a guess.

## Purpose

Other skills in this repo take an event's existence on faith: `framing-metrics` proposes metrics on whatever `tracking-plan.yaml` says is `active`, and any metric-readiness check needs to know whether a metric is actually validated before it can move past "defined" to "baseline." Neither re-implements the actual checking — this skill is that check, factored out once so every caller (and anyone invoking it directly) gets the same answer the same way.

This skill does not decide *whether* to build a metric, and does not itself pull a baseline or compute a readout — it answers exactly one question, "is this event real," at two levels (does the code call it; does the warehouse show it), and stops there.

## Step 0 — Collect input

- **Event(s) to check.** Either named explicitly, or "check everything" — in which case read the target repo's `signals/tracking-plan.yaml` and check every event in it. (If artifacts are configured to live in a separate signals repo per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md`, resolve that destination first and state it explicitly; the relative path under `signals/` is the same either way.)
- **Target repo.** The one whose source code and `tracking-plan.yaml` are in question.
- **Optional: an experiment ID** from your experiment platform. If given, this run also pulls real experiment results (Step 2b), not just a bare event-firing check.
- **Optional: a date window** for the live check (Step 2a). Default to the last 30 days if not given — say so, don't silently assume.

Do not ask about anything else before proceeding.

## Step 1 — Static check (code)

Run `framing-metrics`' own verify script — don't re-implement the scan here:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/framing-metrics/scripts/seed_tracking_plan.py --verify --repo <target-repo> --plan <target-repo>/signals/tracking-plan.yaml
```

(Adjust the `--plan` path to the resolved signals destination if artifacts live in a separate signals repo.)

If `tracking-plan.yaml` doesn't exist yet, say so and stop this step — offer to run `seed_tracking_plan.py --repo <target-repo>` (the seed mode) instead, per `framing-metrics/SKILL.md`'s own instructions for a missing plan; don't duplicate that logic here either.

Record, per event: found in code with a matching trigger (per the plan's own `triggers[]`), found but drifted (trigger path no longer matches — this script's exit code and stdout already say which), or not found in code at all.

## Step 2 — Live check (optional, warehouse query tool if connected)

Check whether a warehouse query tool is connected in this session (whatever your org uses to query its analytics warehouse — an MCP server, a CLI, or similar). If none is connected:

> Say: "Live validation isn't available in this session (no warehouse query tool connected) — reporting the static/code check only. Whether these events reach the warehouse is an open gap, not confirmed either way." Skip to Step 3.

If one is connected, follow that tool's own documented rules for query shapes, allowlists, and known gotchas — read its docs/integration notes first if your setup has them, rather than reconstructing query patterns from memory. The generic cautions that apply to most warehouses:

- **Stale pipelines**: a curated/aggregated table can report 0 for a feature that's still very much in use if its ETL is stale or broken.
- **Naming drift**: the event name in code and the name in the warehouse may differ (prefixes, casing, versioned suffixes) — confirm the mapping before concluding an event is absent.
- **Curated-summary blind spots**: a summary column can hide rows that the underlying detail tables would show.

For the event-precision pitfall specifically — a metric built on a coarser event than the precise one available — see `knowledge/experimentation/common-pitfalls.md`.

### 2a — Does the event fire?

For each event, count rows for it in the appropriate event table over the window, using your warehouse query tool. **Ask which table/schema if it isn't already obvious** (a target repo's own docs, or a prior run's tracking-plan `triggers[]` context, might say). Don't assume one table shape fits all events — front-end UI events and account-grain SQL funnel tables are typically two different worlds, and querying the wrong one manufactures a false "not firing."

Record the row count for the window. Zero is a real, reportable finding — not an error, and not something to explain away. But a `0` from an aggregated/curated table specifically warrants a second look before being reported as confirmed-absent; a direct count against the raw event table is the more trustworthy source when the two disagree.

**What the "second look" concretely means:** trace where the curated number comes from before trusting it — check the table/column's documented lineage if your warehouse catalog exposes it, find the code or pipeline that writes it, and validate the logic against a live sample of raw rows, rather than guessing from the column's name why it might read zero. This is additive to the raw-table recount above, not a replacement for it — run both when the curated number looks wrong.

### 2b — Experiment results (only if an experiment ID was given)

If your experiment platform exposes metadata/analysis tables in the warehouse (and a warehouse query tool is connected), check them for the experiment: pull the experiment's metadata row **and every row** of its per-metric analysis results — never stop at a curated summary column on the metadata table alone, which can hide metrics, arms, or windows the detail rows would show. If no such tables are available, or no warehouse tool is connected, say so plainly and report the experiment-results check as not checked — an open gap, not an assumed pass.

## Step 3 — Synthesize, gap-articulation rule applies

For every event/experiment checked, state plainly what's known and what's a gap: name what's missing, never hypothesize who/what/when will resolve it.

```
| Event | In tracking-plan.yaml? | Code trigger found? | Fires in warehouse (window)? |
|---|---|---|---|
| <name> | active / deprecated / proposed / not registered | yes / no (drifted: <path>) / not checked | <row count>, <window> / not checked / no warehouse tool connected |
```

Follow with a short prose summary naming any genuine gap explicitly (e.g. "`X` is registered `active` and the code trigger is confirmed, but the live check couldn't run this session — whether it reaches the warehouse is unconfirmed, not assumed fine.") — never a single "✅ all good" line that papers over a skipped step. Anything not checked is reported as **not checked**, in those words.

## Common mistakes

| Mistake | Fix |
|---|---|
| Re-implementing the source scan instead of calling `seed_tracking_plan.py --verify` | Reuse it — this skill exists to orchestrate, not duplicate |
| Querying the warehouse from memory instead of the query tool's own documented patterns | Read the tool's docs/integration notes first — allowlists, gotchas, and query shapes live there |
| Trusting a `0` from a curated/aggregated table without a second look | A stale pipeline can report 0 for a feature that's still in use. Recount against the raw event table and trace the curated column's lineage; don't just re-guess |
| Reporting "confirmed broken" from a static-only check (no warehouse tool connected) | Say the live check wasn't possible — never imply certainty a check didn't actually establish |
| Guessing a mechanism for why an event might be missing | State the gap; never hypothesize who/what/when will fix it |
