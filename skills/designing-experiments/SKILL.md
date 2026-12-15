---
name: designing-experiments
description: Design a pre-registered, adequately powered randomized experiment — stage 5 of the ship-to-signal loop. Use when a readout verdict came back INCONCLUSIVE, when a pre/post comparison can't answer a causal question, when the user says "design an experiment" or "A/B test this", when they want sample-size or duration estimates before committing to a test, or when a risky change should be tested behind a holdout before shipping broadly.
---

# designing-experiments

**Reads:** `readout.md` + `metric-proposals.yaml` + `baseline.md` → **Writes:** `experiments/exp-N.yaml` + `exp-N-brief.md` → **Gate:** human takes the proposal to their experimentation platform.

## Purpose

A pre/post readout can establish that something moved; it can never establish *why*, and sometimes (an INCONCLUSIVE verdict, a self-selected observational split) it can't even establish that much. This skill turns that kind of open question — or a risky change the user wants to test before shipping it broadly — into a randomized experiment design: a falsifiable, mechanism-naming hypothesis, minimal variants, a primary metric with guardrails, a sample-size and duration estimate computed by script (never estimated by the model), and a decision rule fixed before any data exists. This is stage 5 of the ship-to-signal loop. It reads what `measuring-impact` and `framing-metrics` already established and writes an artifact a human takes to their own experimentation platform — this skill never runs an experiment, and never talks to one.

## Inputs

- **Release dir** — a `signals/releases/<release-id>/` directory, at whichever root `writing-release-notes` resolved per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md` — artifacts live either repo-local under `signals/` in the target repo, or in a separate signals repo the user set up; the destination is resolved per that contract, never assumed or hardcoded (for the pre-ship-risk entry point below, no earlier stage has run yet to have resolved anything, so resolve it per the same contract before writing). If the user names a release-id, use that directory; otherwise the most recently modified one under `signals/releases/` at that same root. What it needs to already contain depends on which entry point below applies — this skill does not require `readout.md`, `metric-proposals.yaml`, and `baseline.md` to all exist for every invocation.
- **The open question — two entry points**:
  - **Post-readout (the common case)**: usually one `## <metric>` section in `readout.md` carrying `**VERDICT: INCONCLUSIVE**` (its own `Causal note:` typically already names the confound this experiment needs to break, and often the shape of the fix). This entry point needs all three release-dir files: `readout.md` (from `measuring-impact`), the `mp-*` proposal that question traces back to in `metric-proposals.yaml` (from `framing-metrics` — source of the metric's underlying construct and its guardrails), and `baseline.md`.
  - **Pre-ship risk (no readout, possibly nothing else yet either)**: a risky change the user wants to test with a randomized holdout before rolling it out broadly, without waiting for a readout — or even for the change to ship. None of `readout.md`, `metric-proposals.yaml`, or `baseline.md` need exist for this entry point. Ask the user directly for the hypothesis and the primary metric they'd want to protect; step 4's `baseline_rate` input has its own fallback for a metric with no `baseline.md` row to pull from yet.
- **`daily_eligible`** — a volume figure for the population the experiment would randomize. Derive it from data already sitting in the release dir (a `data/dr-*.csv` counting the eligible population per day, cited) if one exists; otherwise ask the user rather than guessing.
- **Optional readiness findings** — same source as `framing-metrics`' own Inputs section: glob `signals/ux-reports/*/readiness-findings.yaml` at the resolved signals root, and apply that skill's grouping/recency rule as written there rather than re-deriving it here (the grouping key, the `usability-audit` `runs[]` flattening step, and the most-recent-`generated_at`-wins tiebreak are defined once, in `framing-metrics/SKILL.md`'s Inputs section — read it there if the exact rule matters, rather than trusting this summary to have stayed in sync with it). Don't require any of this to exist.

Locate this skill's own script and the shared specs: `scripts/power_calc.py` sits next to this `SKILL.md`; the artifact spec and validator live at `${CLAUDE_PLUGIN_ROOT}/spec/experiment-proposal.md` and `${CLAUDE_PLUGIN_ROOT}/spec/validate.py`.

For methodology background — sample-size/power intuition, cohort-construct selection, guardrail-metric selection — see `${CLAUDE_PLUGIN_ROOT}/skills/knowledge/experimentation/sample-size-and-power.md`, `${CLAUDE_PLUGIN_ROOT}/skills/knowledge/experimentation/cohort-and-population-design.md`, and `${CLAUDE_PLUGIN_ROOT}/skills/knowledge/experimentation/guardrail-and-decision-metrics.md` (`${CLAUDE_PLUGIN_ROOT}/skills/knowledge/README.md` for the full index). This is background reading; it never substitutes for `power_calc.py`'s own output (step 5 below).

## Workflow

1. **Restate the open question as a hypothesis.** Take the `readout.md` section's `Causal note:` (or the risky change, if there's no readout yet) and rewrite it as a causal claim that names a mechanism and could turn out to be false: "*X* increases *because* \<mechanism\>" — never a bare "metric goes up." If the causal note already proposes a specific design (e.g. a randomized holdout on a specific nudge), start from that instead of inventing a different one. If a current readiness finding (from the Inputs section above) plausibly names the same mechanism — its `ui_context`/`summary`, or `target.page_title`, describes the same feature this hypothesis is about — incorporate it into the "because" clause and cite the finding explicitly, rather than reconstructing the same mechanism from scratch. Don't force this when the connection is unclear.

   **Before going further, check this question actually has a counterfactual.** Some open questions are measurement/diagnostic — "which of the options people already have do they use, and how much" — about a feature that's always-on for everyone, not a causal comparison against a world where it doesn't exist. There's no meaningful control arm for "what would the mix have been without the feature" when the feature has no off state to assign anyone to. If that's what's actually being asked, say so and stop here — the question stays observational, and this skill isn't the right tool for it. Only proceed past this step for questions with a real alternative world a control arm could represent.

2. **Design minimal variants, and confirm the randomization unit.** Control plus exactly one treatment, unless the user explicitly asks for more arms — each additional arm dilutes traffic per arm and lengthens the experiment (see step 5). Each variant needs a `name` and a `description` precise enough that someone could build it without asking a follow-up question. Before finalizing the design, check what should actually be randomized — a session/visitor, or (for an account-based product) the account/store itself, per the same unit-of-analysis check `framing-metrics` applies. Randomizing at the wrong unit lets one entity bounce between arms across visits, which breaks the experience and makes a depth-shaped metric (one that needs a consistent identity across the whole window) unusable.

3. **Set the primary metric and guardrails.**
   - **Primary metric**: built from the same underlying construct the source proposal's `primary_metric` was measuring, but re-operationalized for a *randomized* comparison if the original was an observational one (a proposal that compared self-selected takers against the rest of their own cohort is measuring something a randomized control/treatment split does not reproduce — the experiment's primary metric should compare the same outcome between arms instead, which is exactly what fixes the self-selection problem the readout flagged). If the source proposal's own rationale already distinguishes reach (converts at all) from depth (does more once converted) — see `framing-metrics`' same distinction — preserve that distinction here rather than collapsing back to whichever is simpler to randomize; a binary "≥1" primary metric answers reach, not depth, no matter how it's phrased.
   - **Guardrails**: carry the source proposal's own `guardrails[]` over verbatim if it has any. If it doesn't (an observational proposal that shipped no behavior of its own has nothing to guard) but the *treatment variant designed here does* introduce new behavior, that behavior needs its own guardrail — check the sibling proposal for the same `change_id` first; if one of its guardrails names a plausible failure mode for this treatment's actual mechanism, reuse it rather than leaving guardrails empty. A guardrail must always name a specific, mechanism-tied failure ("this prompt could add friction to the completion flow, suppressing X"), never a generic "make sure nothing broke." **If the primary metric measures depth, add a reach guardrail** (the same "≥1"-shaped rate the depth metric deliberately avoided using as its primary, now repurposed as a `not_down` guardrail) — otherwise a depth win bought by losing reach would pass undetected.

4. **Fill in the power inputs, each cited.**
   - `baseline_rate`: the current rate of the primary metric, pulled from `baseline.md` (or `readout.md`'s Level line if `baseline.md` has no matching row) — cite the source file and the number as stated there. For the pre-ship risk entry point, where neither file exists yet, ask the user for the current rate directly and cite that conversation as the source instead — the field still needs a real, defensible number, just not necessarily one read from a sibling artifact.
   - `mde_relative`: the smallest relative effect that would actually change the ship/kill decision — not the smallest effect the script *could* detect. State the reasoning: what does an effect below this threshold fail to justify (the cost of shipping the treatment permanently, the friction it adds, the resourcing it would consume)? A too-small `mde_relative` chosen just to make the number "rigorous" is how the impracticality rule in step 5 gets triggered for no real reason.
   - `daily_eligible`: from the data cited in Inputs, or from the user.
   - `alpha` / `power`: default to `0.05` / `0.8` unless the user specifies otherwise.

5. **Run `power_calc.py` and copy its output verbatim.**

   ```
   python3 <skill-dir>/scripts/power_calc.py \
     --baseline-rate <p1> --mde-rel <mde> --daily-eligible <n> \
     [--alpha 0.05] [--power 0.8] [--variants 2]
   ```

   Copy `n_per_arm` and `est_duration_days` from the JSON straight into `power.n_per_arm` / `power.est_duration_days` — never adjust, round further, or re-derive them by hand.

   **Impracticality rule**: if `est_duration_days > 56` (8 weeks), the experiment as designed is impractical — say so plainly, don't write it down as if it were a normal plan. Then compute at least one honest alternative, using the same script (never by hand):
   - **Bigger MDE**: re-run with a larger `mde_relative` until `est_duration_days` fits inside 8 weeks, and say plainly what that MDE now *means* in absolute terms (a percentage-point move) and whether that's still a plausible, defensible effect for this change or now an unrealistically large one to expect from it.
   - **Or a different metric**: a higher-baseline-rate or higher-volume proxy for the same underlying question that would resolve faster (e.g. a shorter-horizon retention window, a leading-indicator event) — only if one that genuinely answers the same question exists; don't invent a proxy that changes what's being asked just to shrink the number.
   - Present both the original (impractical) numbers and the alternative in the brief (step 7) — do not silently swap to the alternative and drop the original from the record.
   - The YAML's single `power` block records the **original** design's inputs and outputs — the experiment as first honestly assessed, which is what pre-registration preserves. The alternative's numbers live in the brief; write a separate `exp-N+1.yaml` for the alternative only if the user decides to adopt it.
   - Because `decision_rule` is the one field `${CLAUDE_PLUGIN_ROOT}/spec/experiment-proposal.md` requires and a reader is guaranteed to open even if they never touch the brief, prefix it with a plain flag when this rule triggers: `IMPRACTICAL AS DESIGNED (est. duration > 8 weeks) — see exp-N-brief.md for the assessed alternative before running this.` followed by the normal ship/kill rule. Someone who opens only the YAML must not be able to mistake this `power` block for a design that's ready to run as scoped.

6. **Write `decision_rule`** — the ship/kill rule, in both directions (what happens if the primary metric moves significantly with guardrails holding, and what happens otherwise) — written now, before any experiment data exists. Never left to be filled in after results come back, and never revised once they do.

7. **Write the artifacts.**
   - `<release-dir>/experiments/exp-N.yaml` per `${CLAUDE_PLUGIN_ROOT}/spec/experiment-proposal.md` — filename `exp-N.yaml` (required for `validate.py` to recognize it), `id` matching (`exp-N`), ids sequential across every experiment ever designed for this release (`exp-1`, `exp-2`, ...).
   - `<release-dir>/experiments/exp-N-brief.md` — one page, plain language, four parts: **Why** (the hypothesis and what motivated it), **What** (variants, primary metric, guardrails), **How long** (the power numbers, and the impracticality trade-off from step 5 if it triggered), **What we'll do on each outcome** (the `decision_rule`, restated for a reader who won't open the YAML).

8. **Validate.** `python3 ${CLAUDE_PLUGIN_ROOT}/spec/validate.py <release-dir>/experiments/exp-N.yaml`. Fix and re-run until clean — a validation failure means the file doesn't match the schema, not something to wave through.

## Hard rules

- The LLM never computes a sample size or duration by hand, by approximation, or "roughly matching" a script run from memory — every `n_per_arm` and `est_duration_days` in the YAML must be `power_calc.py`'s own printed output for the exact inputs stated alongside it. A power number that doesn't match a fresh invocation of the script is a defect, not a rounding difference.
- `hypothesis` must name a mechanism — a "because ..." clause that could be wrong. "Metric goes up" is a wish, not a hypothesis, and gets rejected the same way an ungrounded `expected_direction` would in `framing-metrics`.
- `decision_rule` is written before any experiment data exists — never inferred from, or adjusted to fit, a result once one is available.
- If `est_duration_days > 56`, the brief says so in plain words. A YAML that quietly implies a multi-month test, with nothing calling that out, is worse than an honest "this doesn't fit — here's the trade-off."

## Gate

STOP. Human takes the proposal to their experimentation platform — state the resolved destination of `exp-N.yaml`/`exp-N-brief.md` (the repo-local path, or the commit URL in the separate signals repo, per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md`) — state it explicitly alongside the stop message.
