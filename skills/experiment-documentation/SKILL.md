---
name: experiment-documentation
description: Create and maintain a complete experiment document — hypothesis, design, metrics, guardrails, readiness checks — plus a stakeholder-readable HTML summary and, once results exist, a results update and dashboard. Use when documenting a new product experiment or A/B test, when updating an existing experiment doc with win/loss/inconclusive results, when an experiment already has real results but no doc was ever created, or when refreshing a draft's open-items list. Step 0 works out which of those applies; the trigger phrase doesn't decide.
---

# experiment-documentation

**Reads:** existing experiment artifacts (if any) + codebase/feature context + results data the user supplies → **Writes:** `signals/experiments/<slug>.md` + `<slug>.html` (and `<slug>-dashboard.html` once results exist) in the resolved signals location → **Gate:** human reviews before anything is shared outside the repo.

## Purpose

One skill for the whole life of an experiment document, from before launch through final results. What it does on a given run depends on what's already true — whether a doc exists, and whether real data exists — never on which phrase the user happened to use. "Document this experiment" and "update the doc with results" both route through the same Step 0 check.

This file is the router: what to check, which flow that routes to, and what "done" looks like for each flow. The detailed how-to lives in `references/` — read the relevant one when executing that step, not just routing through it.

| Reference file | Covers |
|---|---|
| `references/state-discovery.md` | Step 0.1–0.3 — finding/confirming existing doc state, where the change can be validated, whether a real cohort exists |
| `references/feature-context-discovery.md` | Step 0.1.5 — finding prior design work (PRDs, roadmap/strategy docs, experiment registry) before drafting from scratch |
| `references/measurement-readiness.md` | Step 0.4 — decision-metric sourcing, instrumentation validation, baseline/data readiness |
| `references/results-update.md` | Flow 3/4 — exact value/format/example for each item on the Required Updates checklist |
| `references/dashboard-generation.md` | Flow 3/4 — the chart/trend dashboard artifact: anchor-date rule, glossary, aggregate-only data, honest refresh |
| `references/html-template.md` | The HTML summary's structure, screenshot/Gantt/lightbox rules, placeholders |
| `references/external-readability.md` | The HTML summary's readability rule — self-contained for a reader with zero context |
| `references/readability-review-prompt.md` | The blind-reviewer dispatch for that rule |
| `../signals-storage.md` | Where artifacts land — repo-local `signals/` tree or the user's separate signals repo, resolved before any flow writes |

## Out of scope — bring your own

This skill writes files to the resolved signals location and stops there. It does **not**:

- publish to a wiki or docs platform, or keep any external page in sync;
- create or modify experiments in an experimentation/feature-flag platform, or create issue-tracker tickets;
- export slides to a presentation tool or company template;
- query a data warehouse directly — results data comes from the user, a report they point at, or a query tool they have connected and ask you to use.

If the user wants any of those, that's a separate, explicit ask handled with whatever tooling they provide — never a silent side effect of documenting. The markdown doc is the durable source of truth; anything published elsewhere is a snapshot and should say so on its face (e.g. "Snapshot as of <date> — see <doc path> for the current version").

Also not this skill: verifying event instrumentation as its own deliverable (that's an input this skill may need — Step 0.4), and designing the experiment itself (see `designing-experiments`, if present).

## Step 0 — Determine state

Do this before anything else, on every invocation. Two independent questions: **(1) what stage is the underlying product change at**, and **(2) what stage is the documentation/metrics work at**. A shipped feature can have no doc at all; a drafted doc can describe a change that hasn't merged yet.

- **0.1 — Find (or confirm the absence of) an existing doc, and its state** (draft vs. results-filled). → `references/state-discovery.md`
- **0.1.5 — Feature-context discovery (best-effort).** Before drafting Hypothesis/Metrics from a ticket or a chat message alone, check whether real prior design work exists: linked PRDs/design docs, roadmap/vision/strategy docs, an experiment registry entry. Best-effort means *always attempt with real search discipline*, never *skip when the first search comes up empty*. → `references/feature-context-discovery.md`
- **0.2 — Where can the underlying change be validated, if at all?** Never a blocking gate — a dev/test deploy is already enough. → `references/state-discovery.md`
- **0.3 — Is there a real cohort to baseline against?** This one genuinely gates downstream work — it needs a specific milestone and date. → `references/state-discovery.md`
- **0.4 — Measurement readiness** (only meaningful once 0.3 found a real cohort — otherwise skip to gap articulation): is a decision metric named, validated as firing, and is there real baseline data? → `references/measurement-readiness.md`

### 0.5 — Route

| Doc state (0.1) | Data state (0.2–0.4) | Flow |
|---|---|---|
| No doc | No data (for any reason) | **Flow 1 — Create (draft)** |
| Doc exists, draft | Still no data | **Flow 2 — Refresh the gap statement only** |
| Doc exists (draft or resolved) | Data now available | **Flow 3 — Update with results** |
| No doc | Data already available | **Flow 4 — Create directly in results-filled state** |

## Where artifacts land

Resolve the destination per `../signals-storage.md` **before** any flow writes anything, and state it explicitly in the completion report. The relative layout is the same in both storage modes:

- `signals/experiments/<slug>.md` — the detailed document (source of truth)
- `signals/experiments/<slug>.html` — the stakeholder-readable summary
- `signals/experiments/<slug>-dashboard.html` — chart/trend dashboard (Flow 3/4 only)

In repo-local mode those paths are relative to the project repo. In separate-repo mode the identical relative paths are planted in the user's signals repo via `../signals-storage/write_commit.py`, and the completion report gives the commit/file URL it printed. `<slug>` is a short kebab-case name for the experiment (e.g. `checkout-one-step-signup`), agreed with the user if it isn't obvious.

## The gap-articulation rule (every flow, every step)

State what's known, plainly, with its source. State what's not known as a **specific, named gap** — what exactly is missing — never a hypothesis about who, what, or when will resolve it. Same discipline as for metric names: "`[analyst to configure]`", not a guess.

A gap list is **not write-once**. On every re-run, re-check each previously-noted gap: drop ones that resolved, keep ones that haven't, add new ones. Never carry forward a resolved gap; never silently drop an unresolved one.

**Planned-vs-shipped divergence is its own gap category.** When Step 0.1.5 finds a real prior hypothesis, decision metric, or experiment design that was never realized — never instrumented, or registered but never launched — state *both* sides: what was planned (with its source) and what actually shipped and is measurable today. That's evidence real design work happened; the doc must say so, not report a bare absence.

## Say each fact once

Every fact — a flag's timeline, a ship date, a metric definition — has one natural home: the Executive Summary if it's central, or the section it most directly supports. Write it there, in full, with its evidence. Everywhere else, reference it in a half-sentence ("see Cohorting") instead of restating it. A fact stated four ways drifts out of sync the first time only one copy gets corrected.

## Flow 1 — Create (draft, no results yet)

### Required outputs

1. **Detailed markdown document** — `signals/experiments/<slug>.md`
2. **Editable HTML summary** — `signals/experiments/<slug>.html`, from `template.html` in this skill directory (see `references/html-template.md`)

Both, by default. **Exception:** if the user explicitly asks for only one ("just the HTML", "markdown only"), create just that. Ambiguity defaults to both. Missing a requested output = incomplete work.

Optional, only if requested: a short announcement post draft (`<slug>-announcement.md`) — experiment name, 2–3 sentence summary, launch date, primary metric + guardrail, why it matters, links, team. Concise and scannable; ready to paste wherever the team announces.

### Execution order

1. Resolve the storage destination (`../signals-storage.md`).
2. Gather information (below) — read context first, then ask all remaining questions in one batched message.
3. Create the markdown document.
4. Generate the HTML summary.
5. **Run the readability review on the HTML** (`references/external-readability.md` + `references/readability-review-prompt.md`). Fix flagged violations and re-run, up to 2 rounds; if not clean after 2, say so plainly rather than looping. State which reviewer path ran.
6. Verify the outputs exist at the resolved destination.
7. Report completion with the destination stated explicitly — local paths in repo-local mode, commit/file URL in separate-repo mode.

### Information gathering

**Complete the reading before asking anything.**

1. **Read project context.** `CLAUDE.md` / README (goals, key metrics), Step 0.1.5's findings, any `signals/releases/*/metric-proposals.yaml` or tracking plan already in the repo. Extract: product area and goals, target segments, key metrics, current baselines, related initiatives.
2. **Identify gaps.** Experiment mechanism (randomized test, feature-flag rollout, manual cohort, pre/post), existing links (issue tracker, experiment platform, design doc), metrics and how each is measured, hypothesis and expected impact, timeline and sample size, team (PM, analyst, engineer, designer).
3. **Ask all remaining questions at once**, batched — never one at a time. Cover: hypothesis/expected impact; mechanism and trigger/assignment if any; decision metrics (2–3 max) and informative metrics; how each metric is measured and by whom; existing links; team names; test period; sample/cohort size estimate.

Never create tracker tickets or platform experiments automatically. Ask whether they exist; offer to help create one only if the user asks, and show the config for approval first.

### Document sections

1. **Executive Summary** (2–3 sentences)
2. **Hypothesis** — We believe that [action] will result in [outcome] because [reasoning]; success criteria with specific targets.
3. **Cohorting** — be explicit about mechanism:
   - Randomized test: trigger event (exact name), randomization unit (user/account/session), link to the experiment if one exists.
   - Manual analysis: inclusion/exclusion criteria (specific and measurable), how the cohort is identified.
   - Pre/post: pre and post period dates, how comparability is ensured.
4. **Metrics** — Decision Metrics table (2–3 max) and Informative Metrics table (5–7), columns: `Metric | Baseline | Target | How We Measure | Why It Matters`. Include guardrails explicitly — the metrics that must not get worse for a ship decision.
5. **Implementation** — technical requirements, dependencies, gating mechanism.
6. **Gaps / open items** — per the gap-articulation rule.
7. **Next Steps** — blank at creation unless a real, already-known next step exists. Never fill it with a guess at what results will show.

### Metric naming discipline

**Never invent a metric name.** Use exact names only when the user or a source document provides them. Otherwise describe the measurement without fabricating an identifier:

- Good: "Experiment-platform metric (analyst to configure)"; "Analyst query over the orders table: distinct accounts with ≥1 completed checkout ÷ distinct accounts in cohort, as a %".
- Bad: a plausible-looking snake_case name you made up. It doesn't exist, and someone will go looking for it.

State every metric as numerator / denominator / shape, not a bare event name. Name a proxy as a proxy — never let it quietly stand in for the real target metric.

## Flow 2 — Refresh the gap statement only

Doc exists in draft state; 0.2–0.4 still find no usable data. This flow applies whenever that's true, whether this run's gaps match last run's or not. Re-run 0.2–0.4 and update **only** the gap statement (Gaps section / open-items line) per the gap-articulation rule. Touch nothing else — no hypothesis rewording, no design guesses, no partial results. Report what changed in the gap list and stop.

**Related case: a later commit touches the same experiment.** One experiment (a journey-level improvement) often ships across many commits. Once cohort and metric definitions are validated, a later commit doesn't need them re-derived: re-run the same cohorts/metrics over the window the new commit adds and report the plain delta. Reserve a full Step 0.3 re-investigation for when the mechanism itself changes (new event, new rollout path). Measurement depth should match the level the hypothesis is stated at, not the granularity of any single commit.

## Flow 3 — Update with results

Doc exists (in this skill's format — see `references/state-discovery.md` 0.1) and real results are available.

### Required Updates checklist — the authoritative "is this done" list

**All six required, no exceptions.** Formats and examples: `references/results-update.md`.

1. ✅ **Header state** — win / loss / inconclusive styling set explicitly; never leave the neutral pre-results default in place.
2. ✅ **Header title** — `[Win/Loss/Inconclusive] for [Key Metric] - [Action]`, title-cased.
3. ✅ **Test design section** — all fields filled with actual data (test period, sample size at minimum).
4. ✅ **Decision metrics** — actual results: p-value/stat-sig indicator for a randomized construct, or effect size plus an explicit "no p-value applies" sentence for an observational one. Never demand — or fabricate — a p-value on a comparison that was never randomized.
5. ✅ **Learning metrics** — real findings, placeholder text removed.
6. ✅ **Next steps** — specific action items (blank is only Flow 1's default).

Plus, when the caveat threshold is met (`references/results-update.md`):

7. ✅ **Caveat marker** — `⚠️ Caveat` on the header title line when a significant result outside the primary decision metric warrants one. Symmetric across win/loss/inconclusive, not wins-only.

Plus, whenever the data to build one is available:

8. ✅ **Dashboard artifact** — generated or refreshed per `references/dashboard-generation.md`. Degrades gracefully: if the underlying aggregate data genuinely isn't available this session, name that as an open gap in the doc rather than skipping silently. Never invent a dashboard; its absence doesn't block items 1–6.

Plus, always:

9. ✅ **Readability review re-run on the HTML** — items 1–6 just rewrote its content, and new content is exactly where a fresh violation lands.

Update the markdown doc to match — it stays the source of truth, and the HTML must not contradict it. Report completion with the resolved destination stated explicitly.

## Flow 4 — Create directly in results-filled state

No doc exists, but real results are already known. This is **Flow 1 ∪ Flow 3, run once**: gather information and produce both outputs, skipping every "leave blank / neutral header" draft instruction, and apply the full Flow 3 checklist (including caveat check, dashboard, readability review) in the same pass. If some Flow 1 metadata (team names, links) can't be answered from what's known, ask for those specifically — don't block the whole doc on metadata the results don't need.

## Invariants — check before proceeding

**Process**

| Invariant | Not this |
|---|---|
| Run Step 0 on every invocation, regardless of trigger phrase | "They said 'update the doc' so I'll skip Step 0" |
| "Doc exists, no results" routes to Flow 2 — never a no-op | "Nothing to do" |
| Batch info-gathering questions into one message, after reading context | Asking one at a time, or asking before reading |
| Default to both outputs; honor an explicit single-output request exactly | Creating fewer than requested, or both when they said "just X" |
| Resolve and state the storage destination before/after writing | Writing wherever the session happens to sit, unstated |
| Never create tickets/platform experiments unasked | Assuming they don't exist, or creating placeholders |

**Metrics & cohorting**

| Invariant | Not this |
|---|---|
| Never invent a metric name; exact names from the user/source, or a plain description | A plausible snake_case guess |
| Metric = numerator/denominator/shape | A bare event name |
| Name a proxy as a proxy | Reporting a proxy result as if it settled the target |
| Instrumentation gaps get a specific, named description | "Partially instrumented" |
| Gating mechanism is a code question, usually answerable with high confidence | Calling it unknowable without reading the conditional |
| A flag's allowlist-vs-rollout *configuration* needs its own config source | Inferring config from user recurrence — a percentage rollout buckets deterministically too |
| Construct fits how the change shipped (randomized / full-flip pre-post / adopter-vs-non-adopter); reason about the journey outcome first | Defaulting to population pre/post on the new feature's raw click count |
| Check whether "non-adopter" is really two populations (used the old thing vs. never did this job) | Reporting one non-adopter number unchecked |
| Equal-length matched windows for a recently-formed cohort's delta; long window only for a separate "what's typical" level read | Diffing 30 days against 3 — mechanically shows decline |
| Re-run validated cohorts/metrics over a new commit's window | Fresh Step 0.3 for every incremental ship |
| Check sibling docs under the same initiative before re-deriving shared framing | Reinventing the shared job/metric per feature |
| Caveat marker is symmetric across win/loss/inconclusive | Wins only |
| P-value only for randomized constructs; observational gets effect size + explicit sentence | Fabricating or silently omitting |
| Say each fact once, in its natural home | Restating it in four sections |

**Results completion**

| Invariant | Not this |
|---|---|
| All six Required Updates, plus caveat/dashboard/readability when applicable | Updating 1–2 sections and calling it done |
| Next Steps blank only at Flow 1 creation (absent a known step); Flow 3/4 always fills it | Blank post-results, or guessed pre-results |
| Header state/title match the actual outcome | Mismatched color or title |
| Remove placeholder text once real content exists | Placeholders alongside results |
| Re-verify a pre-filled Test Design section against actual data | "It was already filled in" |

**HTML** (detail in `references/html-template.md`)

| Invariant | Not this |
|---|---|
| HTML matches `template.html`'s structure | Ad-hoc layout |
| Links are clickable `<a>` tags, never contenteditable | Contenteditable links |
| Screenshots use the template's screenshot class alone, no inline size overrides | Inline width/height that overrides the class and blows out the grid |
| Screenshots always get click-to-zoom | Thumbnails with no way to see full resolution |
| Screenshots and a mini-Gantt are additive, not alternatives | Dropping one because the other exists |
| Two treatments get two separate boxes | One combined box |
| Never duplicate an image to fill space | A duplicate where one real image exists |
| Gantt only when there's a real sequence/parallelism story | Generic visual interest |

**If you catch yourself rationalizing around one of these, stop and run Step 0 (or the applicable checklist) properly.**
