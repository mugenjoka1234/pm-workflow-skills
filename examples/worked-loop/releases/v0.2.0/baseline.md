# Baseline — v0.2.0

Baseline window: 2026-06-01 → 2026-06-30 (the 30 days before v0.2.0 shipped on 2026-07-01).

## tasting_note_adoption

- **Level:** Not established. The tasting-note capability (chg-1) didn't exist yet during the baseline window — every full baseline week (2026-06-01, 06-08, 06-15, 06-22) shows `tasting_note_users = 0` by construction, not by rounding (data/dr-1.csv).
- **Trend:** Not established, same reason. The week of 2026-06-29 shows a non-zero read (244/2794 = 8.7%), but that week runs 2026-06-29 → 2026-07-05 and so already includes several post-ship days — it's not a clean baseline data point either; see caveats (data/dr-1.csv).
- **Variance / seasonality caveats:** No pre-existing variability to characterize — there is nothing to baseline for a feature that didn't exist. Do not read the week-of-06-29 figure (8.7%) as a "low starting level"; it is a partial post-ship week, not a baseline week (data/dr-1.csv).

## d7_retention_tasting_vs_all

- **Level:** The overall d7 return rate across the 30 June signup cohorts averages 22.1% (mean of `d7_retained_all / new_users` per cohort) (data/dr-2.csv). The metric this proposal actually asks about — the *tasting-taker* d7 rate vs. the same cohort's overall rate — has no baseline analogue: every June cohort shows `tasting_users = 0`, since the feature didn't exist yet, so there is no tasting subgroup to compare in this window at all.
- **Trend:** The overall d7 rate is flat across the baseline window — first-half cohorts (06-01 → 06-15) average 22.0%, second-half cohorts (06-16 → 06-30) average 22.2%, a ~0.3pp difference that is small relative to the cohort-to-cohort spread noted below (data/dr-2.csv).
- **Variance / seasonality caveats:** Cohort-to-cohort spread in the overall d7 rate is ~1.6pp (population standard deviation across the 30 June cohorts) (data/dr-2.csv). Any later comparison involving the tasting subgroup will need to be read against this level of natural cohort noise, not against a single clean baseline number, since the subgroup itself has no baseline period.

## signup_conversion

- **Level:** 3.15% of visitors completed signup the same day, aggregated across the baseline window (1,070 signups / 34,021 visitors, summed daily counts, not averaged daily ratios) (data/dr-3.csv).
- **Trend:** Mild upward drift within the baseline window itself — first-half (06-01 → 06-15) averages 3.09%, second-half (06-16 → 06-30) averages 3.20%. Small (~0.1pp), but worth naming: a later post-window comparison should be read as "on top of a pre-existing mild upward drift," not against a perfectly flat starting point (data/dr-3.csv).
- **Variance / seasonality caveats:** Daily conversion rate ranges 2.88%–3.50% across the 30 baseline days (population stdev ~0.18pp) (data/dr-3.csv). No material weekday/weekend split in the *rate* itself (weekday mean 3.15%, weekend mean 3.13%) — visitor *volume* is lower on weekends (~955/day vs. ~1,199/day on weekdays), but the conversion rate holds steady across both. The extract has one row per calendar day, 2026-06-01 → 2026-07-26, with no date gaps and no impossible values (no signups exceeding visitors on any day) (data/dr-3.csv). Guardrail: `brew_log_volume` (protects this proposal and others — see brew_log_duplicate_rate below) averages 514.9 brews/day in this same window (stdev ~54.3) (data/dr-4.csv).

## brew_log_duplicate_rate

- **Level:** 4.01% of `brew_logged` events were flagged as a duplicate save, aggregated across the baseline window (619 duplicates / 15,446 brews logged) (data/dr-4.csv).
- **Trend:** Flat to mildly declining within the baseline window — first-half (06-01 → 06-15) averages 4.04%, second-half (06-16 → 06-30) averages 3.98% (data/dr-4.csv).
- **Variance / seasonality caveats:** Daily duplicate rate ranges 3.59%–4.43% across the 30 baseline days (population stdev ~0.25pp) (data/dr-4.csv). The extract has one row per calendar day, 2026-06-01 → 2026-07-26, no date gaps, no duplicate count ever exceeds `brews_logged` on any row. Guardrail: `brew_log_volume` (same column, same window) averages 514.9 brews/day (stdev ~54.3) — see signup_conversion above for the same figure; it isn't recomputed twice (data/dr-4.csv).
