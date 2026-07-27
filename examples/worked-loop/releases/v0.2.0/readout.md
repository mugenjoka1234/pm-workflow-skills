# Readout — v0.2.0

Baseline window: 2026-06-01 → 2026-06-30. Post window: 2026-07-02 → 2026-07-26. v0.2.0 shipped four changes on 2026-07-01 (chg-1 tasting notes, chg-2 one-step signup, chg-3 brew-log dedupe fix, chg-4 digest opt-in) — every verdict below was read against a window in which all four landed simultaneously; see each Causal note.

## tasting_note_adoption

- **Level:** Across the three post weeks that fall entirely inside the post window (2026-07-06, 07-13, 07-20), weekly adoption reads 15.0%, 16.6%, and 14.8% of WAU respectively — roughly 15–16.5% of weekly active users add at least one tasting note in a given week (data/dr-1.csv). The week of 2026-06-29 (8.7%) is excluded from this read — it runs 2026-06-29 → 2026-07-05 and straddles the ship day, so it's a ramp/partial week, not a clean post-window week (data/dr-1.csv).
- **Trend:** Adoption rises from the ramp week (8.7%) into week two (15.0% → 16.6%) then eases slightly in week three (16.6% → 14.8%) — a plateau in the mid-teens rather than a first-week spike that decays away, which reads as steady usage rather than pure novelty, though three weeks is not much to call a trend on (data/dr-1.csv).
- **Variance / seasonality caveats:** Only three full post weeks exist in this extract — too few to separate a genuine plateau from early-stage noise. Guardrail `brew_log_volume` held across the same window (521.8 brews/day post vs. 514.9 baseline, +1.4%, well inside baseline's own ~54.3 stdev — see baseline.md) (data/dr-4.csv), so the tasting-note step doesn't appear to be pushing people to abandon brew logging altogether.

**No verdict rendered.** This metric has no pre-existing baseline to be MOVED away from or FLAT within — the capability didn't exist before chg-1 shipped (see baseline.md's "Not established"). The data itself was obtained cleanly, so `DATA GAP` doesn't apply either. Judged only against the qualitative expectation in mp-1's rationale ("up" = adoption into a recurring weekly habit, not a first-day novelty spike): ~15–16.5% of WAU adding a tasting note most weeks reads as healthy, real adoption for a brand-new optional feature. That is a level judgment, not a statistical verdict, and should be read as such — there is no `Pre-registered direction:` / `Causal note:` pair for a comparison that was never structurally possible.

Downstream: `publishing-reports`'s "Expected vs observed" table should carry this row as `expected: up`, `observed: level read (no baseline) — ~15–16.5% of WAU/week` rather than leaving the verdict column blank or inventing a MOVED/FLAT that was never computed.

## d7_retention_tasting_vs_all

- **Level:** Over the 19 post-window cohorts mature enough to have a final d7 read as of this extract (cohort_date 2026-07-01 → 2026-07-19), the tasting-note-taker d7 rate averages 0.87 percentage points *higher* than the same cohort's overall d7 rate (data/dr-2.csv).
- **Trend:** The gap does not move in one direction across the window — cohort to cohort it swings between −5.0pp and +5.8pp: 13 of the 19 cohorts show a positive gap, 5 negative, 1 exactly flat (data/dr-2.csv). No widening or narrowing pattern across the three post weeks.
- **Variance / seasonality caveats:** Cohort-to-cohort spread (population stdev ~2.72pp) is more than 3x the size of the mean gap itself (0.87pp) (data/dr-2.csv). This gap-metric has no baseline analogue of its own — every June cohort had zero tasting-note takers (baseline.md) — so this is a within-post-window, self-selected comparison (tasting-note takers vs. the same cohort's overall rate), not a pre/post one on top of that.

**VERDICT: INCONCLUSIVE**
Pre-registered direction: up — not met
Causal note: This was never going to be more than correlational even with a clean signal — tasting-note takers are self-selected, not randomly assigned, so a real gap could just mean more-invested users both take notes and retain better, independent of notes causing anything. On top of that, the mean gap (+0.87pp) is small relative to cohort-to-cohort noise (stdev ~2.72pp, individual gaps ranging −5.0pp to +5.8pp with sign flips throughout — data/dr-2.csv), so there isn't even a clean correlation to explain yet. Confounders also include the three other changes shipped in this same release (chg-2's one-step signup, chg-3's dedupe fix, chg-4's digest opt-in) and any ordinary July seasonality — none of this isolates tasting notes as a retention driver. More post weeks would narrow the noise band but would not fix the self-selection problem; recommend routing to designing-experiments for a randomized test (e.g., a prompt-after-brew nudge run against a randomized holdout) rather than re-reading the same observational cohorts longer.

## signup_conversion

- **Level:** 3.15% → 3.80%, a ~20.7% relative lift (1,070 signups / 34,021 visitors baseline vs. 1,069 signups / 28,156 visitors post — summed daily counts, not averaged daily ratios) (data/dr-3.csv).
- **Trend:** Stable across the post window rather than a one-day jump that fades — first-half of post (07-02 → 07-14) averages 3.77%, second-half (07-15 → 07-26) averages 3.82% (data/dr-3.csv).
- **Variance / seasonality caveats:** Post daily conversion ranges 3.41%–4.16% (stdev ~0.20pp), clearly above the entire baseline range of 2.88%–3.50% (data/dr-3.csv) — the shift is not a couple of good days. Average daily visitor traffic is essentially unchanged (baseline ~1,134/day vs. post ~1,126/day), so this reads as a genuine rate change, not a traffic-mix artifact. Guardrail `brew_log_volume` held (521.8 vs. 514.9 brews/day baseline, +1.4%, well inside baseline's own variability) (data/dr-4.csv) — cutting a signup step doesn't appear to have let through a wave of visitors who sign up but never engage.

**VERDICT: MOVED**
Pre-registered direction: up — met
Causal note: This is a pre/post comparison, not a causal claim. Three other changes shipped in this same release window — chg-1 (tasting notes), chg-3 (brew-log dedupe fix), chg-4 (digest opt-in) — plus any ordinary July seasonality could each be contributing to broader traffic or engagement shifts that this comparison cannot separate from the signup-flow change itself. A causal read would need signup_conversion compared between the one-step and two-step flows within the same week (a flag-gated rollout to a randomized split of visitors), not a single release cutover.

## brew_log_duplicate_rate

- **Level:** 4.01% → 0.19%, a ~95.2% relative drop (619 duplicates / 15,446 brews logged baseline vs. 25 duplicates / 13,046 brews logged post) (data/dr-4.csv).
- **Trend:** Steady and low across the whole post window, not a one-day blip — first-half of post averages 0.19%, second-half averages 0.19% (data/dr-4.csv).
- **Variance / seasonality caveats:** Post daily duplicate rate ranges 0.165%–0.239% (stdev ~0.02pp), tightly clustered and nowhere near the baseline's 3.59%–4.43% range (data/dr-4.csv). Guardrail `brew_log_volume` held (521.8 vs. 514.9 brews/day baseline, +1.4%, well inside baseline's own ~54.3 stdev — see baseline.md) (data/dr-4.csv) — the dedupe guard is suppressing duplicates specifically, not legitimate saves generally, which would have shown up as a volume drop instead.

**VERDICT: MOVED**
Pre-registered direction: down — met
Causal note: Flat-to-lower volume alongside a near-total drop in the duplicate rate is consistent with chg-3's dedupe guard working as intended, but a pre/post comparison alone doesn't prove it — a concurrent drop in duplicate-prone usage patterns (e.g., from chg-2's simplified signup changing who's using the app, or chg-1's new tasting-note step changing the save flow's timing) could coincide with the same release cutover. The three other changes in this release (chg-1, chg-2, chg-4) and ordinary seasonality remain unruled-out. Isolating cause would need the duplicate rate compared between the fixed and unfixed builds within the same week (a flag-gated rollout), not a single release cutover.

## digest_opt_in

- **Level:** Not measurable. `digest_opt_in` fires from chg-4's digest opt-in checkbox but was never registered in `signals/tracking-plan.yaml` — `framing-metrics` logged this as a gap for chg-4 (`metric-proposals.yaml` `gaps[0]`) rather than drafting a proposal, so no data request was ever filed and no fulfilled data covers it.
- **Trend:** N/A — no proposal was ever registered, so there is nothing to trend.
- **Variance / seasonality caveats:** N/A — no data was ever collected.

**VERDICT: DATA GAP**
Pre-registered direction: none registered — n/a
Causal note: No causal claim is possible without a measurement at all. Unlike the other `DATA GAP` case this spec anticipates (a proposal that pre-registered a direction but whose data never came back), chg-4 never became a proposal in the first place — there is no `expected_direction` to report, hence `none registered` rather than the usual `<up|down|not_down|not_up>` value in the first slot. Before this is attempted in a future release, register `digest_opt_in` in `tracking-plan.yaml` (status: active, with its trigger and properties) per `metric-proposals.yaml`'s gap note, so a real data request can be filed next time.

Downstream: `publishing-reports`'s "Expected vs observed" table should carry this row as `expected: none registered`, `observed: DATA GAP` — not as a parsing exception to special-case away.
