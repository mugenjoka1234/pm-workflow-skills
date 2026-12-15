# Results update — Flow 3/4 detail

Referenced from `SKILL.md`'s Flow 3 and Flow 4. The checklist in `SKILL.md` is the authoritative "is this done" list; this file is the exact values, formats, and examples for each item. Apply every item to the HTML summary, and mirror the substance in the markdown doc (the source of truth — the two must never contradict).

## 1. Header state

Set the header's outcome class explicitly — `state-win`, `state-loss`, or `state-inconclusive` (see `html-template.md`):

```html
<header class="header-box state-win">   <!-- green -->
<header class="header-box state-loss">  <!-- red -->
<header class="header-box state-inconclusive"> <!-- gray -->
```

The pre-results default is a neutral slate. Inconclusive gray is a deliberate, different resolved state — set it explicitly, never "leave the default alone."

Decide the outcome from the decision metric against the pre-registered success criteria, not from whichever metric looks best after the fact. If the criteria were never written down, say that in the doc and state the basis used instead.

## 2. Header title (and the caveat marker)

**Format:** `[Win/Loss/Inconclusive] for [Key Metric] - [Action]`, with `⚠️ Caveat` appended when the caveat rule below applies.

Everything after "for" is title case; space-dash-space before the action; the action is title case too ("Roll Out", "Roll Back", "Extend Test", "Iterate").

Examples:

- "Win for Setup Completion - Roll Out"
- "Loss for Checkout Conversion - Roll Back"
- "Inconclusive for Activation Rate - Extend Test"
- "Win for Event Completion Rate - Roll Out ⚠️ Caveat"

### The caveat marker — when and how

Don't add a fourth header state. Append the marker inline on the title line, alongside whichever outcome applies — **the rule is symmetric across win, loss, and inconclusive**, not wins-only. A loss can have an unexpected upside worth flagging just as much as a win can have an unexpected downside.

**Threshold:** if any metric other than the primary decision metric(s) already reflected in the headline shows a significant (randomized) or material (observational) result, the marker is required.

- **Structured results available** (experiment-platform export, results table): check *every* metric row, not just the ones a scorecard happened to configure as "informative" or "guardrail" — a curated list can omit the one that matters. Check significance *and direction* (is bigger better for this metric, and which way did it move?).
- **Unstructured results** (a summary doc, a chat message): there is no structured signal to check. Ask directly during info-gathering — "any other significant finding, positive or negative, outside the primary decision metric?" — never infer one from prose.

When the marker applies, name the specific metric and direction in the Learning section. The header marker just ensures a reader skimming only the title doesn't assume "no caveats."

## 3. Test design section

Fill in **all** fields with actuals from the completed test:

- **Experiment Type** — usually stays as documented; correct it if reality differed (e.g. planned randomized, shipped as a flag rollout).
- **Test Period** — actual start/end dates.
- **Sample Size** — actual participants and split (e.g. "12,480 accounts, split 50/50").
- **Target Audience** — usually stays; note any narrowing that actually happened.
- **Methodology** — usually stays; update if the construct changed.

Re-verify pre-filled fields against actual data rather than assuming they're still correct.

## 4. Decision metrics

Randomized construct:

```html
<li><strong>[Metric Name]:</strong> Lift of <span class="highlight">[+X.X%]</span>
([treatment%] vs [control%]); p-value = [0.XXX] [✓ Stat sig / Not stat sig]</li>
```

Examples:

- "Setup Completion: Lift of +15.2% relative (29.2% vs 20.9%); p-value = 0.013 ✓ Stat sig"
- "Catalog Creation Rate: Lift of +2.1% relative (12.3% vs 10.2%); p-value = 0.341 Not stat sig"
- "60-Day Activation: not yet mature — readable after <date>"

State whether a lift is relative or percentage-points; mixing the two is the most common way results get misread. Use HTML comments sparingly for authoring notes (`<!-- needs more time to mature -->`), never as a substitute for visible text a reader needs.

### A p-value only applies to a randomized construct

Required whenever there's a real control/treatment assignment — never omit it there. It does **not** apply to an observational construct (full-flip pre/post, adopter-vs-non-adopter): there is no randomization to compute significance against, and inventing one — or silently omitting the line as if forgotten — are both wrong. Observational format:

```html
<li><strong>[Metric Name]:</strong> [+X.X%] ([post] vs [pre/non-adopter baseline])
— observational comparison, no p-value applies (no randomized assignment to
test significance against)</li>
```

State effect size and direction plainly either way; only the significance apparatus differs. For observational reads, also state the main confound in one plain sentence (e.g. "adopters may simply be more active users to begin with").

## 5. Learning metrics

Real findings, placeholder text removed. Include: informative-metric results, engagement/completion/drop-off rates, unexpected findings, behavior patterns — and any caveat-triggering finding, named specifically.

Before (draft): "Key informative metrics: per-step completion, wizard abandonment, support contact rate."
After (results): "**7-Day First Active Use:** flat between control and treatment. **Wizard Completion:** 75% of accounts that entered the wizard finished it."

## 6. Next steps

Specific actions with owner/timeline where known; follow-up experiments; analyses to run as cohorts mature. Replace empty placeholders — a blank Next Steps after results is incomplete work.

Examples:

- "Report 30-day and 60-day activation over the next 1–2 months as cohorts mature (owner: analyst)."
- "Expand the setup wizard to mobile given the completion gain; design the follow-up test."

(Flow 1 draft creation is the only state where Next Steps stays blank by default.)

## Information sources

Results can come from: the user's message, a results document or report, an experiment-platform export, an analyst summary, or a dashboard the user points at. This skill doesn't query a warehouse itself; if the user has a query tool connected and asks you to use it, aggregate values only — rates, deltas, p-values, never raw per-user rows into the doc.

**Extract before updating:** outcome, test period, sample size, decision metrics with values/lift/significance (or effect size + no-p-value sentence), any caveat-triggering finding, learning metrics, next steps. If any of these is missing, that's a named gap — ask, or record it; don't fill it with a plausible value.
