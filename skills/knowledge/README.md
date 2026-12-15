# Experimentation Knowledge Base

**ref-version:** 2.0.0
**last-updated:** 2026-08-22
**Status:** Live. Plain markdown, read directly — no build step, no graph, no query tool.

---

## What's here

`skills/knowledge/experimentation/` — topic-split reference files on general experiment-design
methodology, plus this repo's own accumulated pitfalls:

- `sample-size-and-power.md` — MDE selection, power, why you can't estimate sample size by feel
- `cohort-and-population-design.md` — matching a comparison construct to how a change actually
  ships (flag/no-flag, experiment-platform allocation, population-wide rollout)
- `guardrail-and-decision-metrics.md` — picking a decision metric vs. guardrails, avoiding metric
  sprawl
- `pre-registration-and-peeking.md` — why repeated early-checking inflates false positives; pre/post
  vs. pre-registered
- `common-pitfalls.md` — this repo's own 4 named framing pitfalls, with concrete examples

## How to use

Read the relevant file directly — no setup, no CLI, no availability check:
- `skills/knowledge/experimentation/<file>.md`, in a checkout of this repo
- `${CLAUDE_PLUGIN_ROOT}/skills/knowledge/experimentation/<file>.md`, when running as the installed
  plugin

## Scope: methodology, not data availability

This knowledge base answers "how should I think about this experiment's design" — not "does this
event actually fire" or "what does this table contain." For data-availability questions, use
whatever warehouse query tool your org has connected (if any), following that tool's own
documentation — see `skills/validating-event-instrumentation/SKILL.md` for the checking workflow.
Don't duplicate warehouse-specific table/tool knowledge here; it belongs with the tool that owns it.

## Where this lives

This knowledge base ships as part of the public
[pm-workflow-skills](https://github.com/mugenjoka1234/pm-workflow-skills) repo. Every consuming
skill points at the one copy in that checkout via `${CLAUDE_PLUGIN_ROOT}/skills/knowledge/`
rather than keeping its own duplicate.

## Referenced by

- `skills/designing-experiments/SKILL.md` — methodology background for sample-size/power intuition,
  cohort-construct selection, and guardrail-metric selection (never a substitute for
  `power_calc.py`'s own output)
- `skills/framing-metrics/SKILL.md` — guardrail-vs-decision-metric selection background
- `skills/measuring-impact/SKILL.md` — why repeated early-checking inflates false positives
- `skills/validating-event-instrumentation/SKILL.md` — the event-precision pitfall specifically
