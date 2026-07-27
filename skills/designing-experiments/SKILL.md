---
name: designing-experiments
description: Design a pre-registered, adequately powered randomized experiment — stage 5 of the ship-to-signal loop. Use when a readout verdict came back INCONCLUSIVE, when a pre/post comparison can't answer a causal question, when the user says "design an experiment" or "A/B test this", when they want sample-size or duration estimates before committing to a test, or when a risky change should be tested behind a holdout before shipping broadly.
---

# designing-experiments

**Reads:** `readout.md` + `metric-proposals.yaml` + `baseline.md` → **Writes:** `experiments/exp-N.yaml` + `exp-N-brief.md` → **Gate:** human takes the proposal to their experimentation platform.

## Purpose

A pre/post readout can establish that something moved; it can never establish *why*, and sometimes (an INCONCLUSIVE verdict, a self-selected observational split) it can't even establish that much. This skill turns that kind of open question — or a risky change the user wants to test before shipping it broadly — into a randomized experiment design: a falsifiable, mechanism-naming hypothesis, minimal variants, a primary metric with guardrails, a sample-size and duration estimate computed by script (never estimated by the model), and a decision rule fixed before any data exists. This is stage 5 of the ship-to-signal loop. It reads what `measuring-impact` and `framing-metrics` already established and writes an artifact a human takes to their own experimentation platform — this skill never runs an experiment, and never talks to one.

## Inputs

- **Release dir** — a `signals/releases/<release-id>/` directory containing `readout.md` (from `measuring-impact`), `metric-proposals.yaml` (from `framing-metrics`), and `baseline.md`. If the user names a release-id, use that directory; otherwise the most recently modified one under `signals/releases/`.
- **The open question** — usually one `## <metric>` section in `readout.md` carrying `**VERDICT: INCONCLUSIVE**` (its own `Causal note:` typically already names the confound this experiment needs to break, and often the shape of the fix). Also usable for a risky pre-ship change the user wants to test with a randomized holdout before rolling it out broadly, without waiting for a readout at all.
- **The `mp-*` proposal** that question traces back to, in `metric-proposals.yaml` — source of the metric's underlying construct and its guardrails.
- **`daily_eligible`** — a volume figure for the population the experiment would randomize. Derive it from data already sitting in the release dir (a `data/dr-*.csv` counting the eligible population per day, cited) if one exists; otherwise ask the user rather than guessing.

Locate this skill's own script and the shared specs relative to this file: `scripts/power_calc.py` sits next to this `SKILL.md`; the artifact spec and validator live two directories up, at `../../spec/experiment-proposal.md` and `../../spec/validate.py`.

## Workflow

1. **Restate the open question as a hypothesis.** Take the `readout.md` section's `Causal note:` (or the risky change, if there's no readout yet) and rewrite it as a causal claim that names a mechanism and could turn out to be false: "*X* increases *because* \<mechanism\>" — never a bare "metric goes up." If the causal note already proposes a specific design (e.g. a randomized holdout on a specific nudge), start from that instead of inventing a different one.

2. **Design minimal variants.** Control plus exactly one treatment, unless the user explicitly asks for more arms — each additional arm dilutes traffic per arm and lengthens the experiment (see step 5). Each variant needs a `name` and a `description` precise enough that someone could build it without asking a follow-up question.

3. **Set the primary metric and guardrails.**
   - **Primary metric**: built from the same underlying construct the source proposal's `primary_metric` was measuring, but re-operationalized for a *randomized* comparison if the original was an observational one (a proposal that compared self-selected takers against the rest of their own cohort is measuring something a randomized control/treatment split does not reproduce — the experiment's primary metric should compare the same outcome between arms instead, which is exactly what fixes the self-selection problem the readout flagged).
   - **Guardrails**: carry the source proposal's own `guardrails[]` over verbatim if it has any. If it doesn't (an observational proposal that shipped no behavior of its own has nothing to guard) but the *treatment variant designed here does* introduce new behavior, that behavior needs its own guardrail — check the sibling proposal for the same `change_id` first; if one of its guardrails names a plausible failure mode for this treatment's actual mechanism, reuse it rather than leaving guardrails empty. A guardrail must always name a specific, mechanism-tied failure ("this prompt could add friction to the completion flow, suppressing X"), never a generic "make sure nothing broke."

4. **Fill in the power inputs, each cited.**
   - `baseline_rate`: the current rate of the primary metric, pulled from `baseline.md` (or `readout.md`'s Level line if `baseline.md` has no matching row) — cite the source file and the number as stated there.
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

6. **Write `decision_rule`** — the ship/kill rule, in both directions (what happens if the primary metric moves significantly with guardrails holding, and what happens otherwise) — written now, before any experiment data exists. Never left to be filled in after results come back, and never revised once they do.

7. **Write the artifacts.**
   - `<release-dir>/experiments/exp-N.yaml` per `../../spec/experiment-proposal.md` — filename `exp-N.yaml` (required for `validate.py` to recognize it), `id` matching (`exp-N`), ids sequential across every experiment ever designed for this release (`exp-1`, `exp-2`, ...).
   - `<release-dir>/experiments/exp-N-brief.md` — one page, plain language, four parts: **Why** (the hypothesis and what motivated it), **What** (variants, primary metric, guardrails), **How long** (the power numbers, and the impracticality trade-off from step 5 if it triggered), **What we'll do on each outcome** (the `decision_rule`, restated for a reader who won't open the YAML).

8. **Validate.** `python3 ../../spec/validate.py <release-dir>/experiments/exp-N.yaml`. Fix and re-run until clean — a validation failure means the file doesn't match the schema, not something to wave through.

## Hard rules

- The LLM never computes a sample size or duration by hand, by approximation, or "roughly matching" a script run from memory — every `n_per_arm` and `est_duration_days` in the YAML must be `power_calc.py`'s own printed output for the exact inputs stated alongside it. A power number that doesn't match a fresh invocation of the script is a defect, not a rounding difference.
- `hypothesis` must name a mechanism — a "because ..." clause that could be wrong. "Metric goes up" is a wish, not a hypothesis, and gets rejected the same way an ungrounded `expected_direction` would in `framing-metrics`.
- `decision_rule` is written before any experiment data exists — never inferred from, or adjusted to fit, a result once one is available.
- If `est_duration_days > 56`, the brief says so in plain words. A YAML that quietly implies a multi-month test, with nothing calling that out, is worse than an honest "this doesn't fit — here's the trade-off."

## Gate

STOP. Human takes the proposal to their experimentation platform.
