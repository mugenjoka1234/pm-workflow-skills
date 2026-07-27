# exp-1 — Prompt-after-brew nudge for d7 retention

Follows up on `mp-2` (`readout.md`'s `d7_retention_tasting_vs_all` section, **VERDICT: INCONCLUSIVE**).

## Why

The v0.2.0 readout found tasting-note takers returning at d7 about 0.87pp higher than
their own cohort's overall rate — but that gap is small relative to cohort-to-cohort
noise (stdev ~2.72pp, individual cohort gaps ranging −5.0pp to +5.8pp with sign flips
throughout, data/dr-2.csv), and even a clean gap would only ever have been correlational:
tasting-note takers are self-selected, not randomly assigned, so a real gap could just
mean more-invested users both take notes and retain better, independent of notes causing
anything (readout.md's Causal note).

**Hypothesis:** Prompting new brewers for a tasting note immediately after their brew
finishes increases d7 retention, *because* logging a personal tasting impression while
the memory is freshest turns a one-off brew into a record worth coming back to check —
giving the brewer a concrete reason to return within the week, rather than merely adding
one more event to the log. Randomizing who sees the prompt removes the self-selection
problem the observational read couldn't get around.

## What

- **Control:** no prompt; brew-completion screen unchanged.
- **Treatment (`prompt-after-brew`):** one-tap tasting-note prompt shown on the
  brew-completion screen immediately after the brew finishes.
- **Primary metric:** `d7_retention_new_brewers` (event: `brew_logged`) — d7 return rate
  of newly signed-up brewers, compared **between arms** (treatment vs. control), not
  within a self-selected subgroup as `mp-2` was forced to read it.
- **Guardrail:** `brew_log_volume` (event: `brew_logged`, `not_down`) — carried over from
  `mp-1`, the sibling proposal on the same change (`chg-1`). `mp-2` itself registered no
  guardrail because it was a purely observational read with no behavior change of its
  own; this design *does* introduce a new behavior (an extra tap on the completion
  screen), so it needs one — the prompt could add enough friction to the completion
  flow that some brewers abandon or delay logging the brew altogether, which would
  suppress `brew_log_volume` and undercut the whole feature area, not just this metric.

## How long

Baseline: `d7_retention_new_brewers` baseline rate 22.1% (mean of `d7_retained_all /
new_users` across the 30 June cohorts, `baseline.md`, data/dr-2.csv) → `baseline_rate:
0.221`.

`mde_relative: 0.10` — the smallest relative lift that would actually flip the ship
decision. Making this prompt permanent adds a tap to *every* brew completion, not just
for users who'd have opted in on their own; below roughly a 10% relative lift (~2.2pp,
22.1% → ~24.3%), the retention gain plausibly doesn't outweigh the added friction across
the whole user base, so an effect smaller than that wouldn't change what we'd do even if
it were real.

`daily_eligible: 42` — average daily new-brewer signups in the post window
(2026-07-02 → 2026-07-19, 18 days, avg 42.3 → 42; data/dr-2.csv `new_users` column),
consistent with data/dr-3.csv's ~1,200 visitors/day × ~3.5% signup conversion (~42–43/day).

```
python3 skills/designing-experiments/scripts/power_calc.py \
  --baseline-rate 0.221 --mde-rel 0.10 --daily-eligible 42
→ n_per_arm: 5724, n_total: 11448, est_duration_days: 273
```

**273 days is not practical — this experiment as designed does not fit in 8 weeks.**
Two alternatives, computed the same way (never estimated):

1. **Bigger MDE.** Re-running at `mde_rel: 0.23` (the smallest MDE that still fits inside
   56 days at this traffic) gives `n_per_arm: 1125`, `est_duration_days: 54`. But 0.23
   relative means detecting a jump from 22.1% to ~27.2% — an absolute lift of ~5.1
   percentage points from a single one-tap prompt. That's a much bigger effect than a
   UI nudge like this one plausibly produces; treating "fits in 8 weeks" as sufficient
   here would mean pre-committing to walk away from a real, smaller, still-decision-worthy
   effect (like the 10% one above) without ever being powered to see it.
2. **Different metric.** A shorter-horizon proxy — e.g. d1 (next-day) return instead of
   d7 — would have a higher baseline rate and mature in a fraction of the time, at the
   cost of answering a narrower question (does the prompt move next-day return, not
   whether it moves a full week later). Only worth it if d1 is itself a decision-relevant
   metric, not merely a faster stand-in.

Recommendation to the human: neither alternative is a free lunch. If the d7, 10%-lift
question is the one that actually needs answering, the honest options are wait ~9 months,
find a way to raise `daily_eligible` (e.g. expand eligibility beyond current traffic), or
accept the narrower/faster d1 proxy in (2) with its own follow-up if it lifts.

## What we'll do on each outcome

Pre-registered decision rule (see `exp-1.yaml`):

- **Primary metric significantly higher in treatment, guardrail holds** → ship
  `prompt-after-brew` as the new default.
- **No significant lift** → kill; don't ship the prompt on this evidence.
- **Lift, but `brew_log_volume` drops in treatment** → kill; the guardrail failure
  overrides a primary win — the friction cost isn't worth it as designed. Consider a
  lower-friction variant (dismissible prompt, brief delay) before re-testing rather than
  re-running this exact design.
