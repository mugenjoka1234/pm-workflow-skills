# Readout — v0.2.0

## tasting_note_adoption

- **Level:** 13.4% of weekly active users added at least one tasting note in the post window (2026-07-02 → 2026-07-26), up from the ~9% baseline (data/dr-1.csv).
- **Trend:** Adoption climbs steadily across the post window rather than spiking in week one and decaying — consistent with habit formation, not novelty (data/dr-1.csv).
- **Variance / seasonality caveats:** The post window excludes the 2026-06-15 holiday-week outlier noted in baseline.md, so this is a comparison against the clean baseline weeks (data/dr-1.csv).

**VERDICT: MOVED**
Pre-registered direction: up — met
Causal note: This is a pre/post comparison, not a causal claim — v0.2.0 shipped chg-2 in the same window, and nothing here isolates tasting notes as the cause of the adoption change. A causal read would need the prompt-after-brew experiment in experiment-proposal.yaml (exp-1) run against a randomized holdout.

## brew_log_volume

- **Level:** 4.0 brew_logged events per weekly active user in the post window, statistically indistinguishable from the 4.1 baseline (data/dr-2.csv).
- **Trend:** No week in the post window falls outside the weekday/weekend banding described in baseline.md (data/dr-2.csv).
- **Variance / seasonality caveats:** One post-window week (2026-07-20) is a partial week in the raw extract; check `row_count` in dr-2's fulfillment metadata before treating it as a full week (data/dr-2.csv).

**VERDICT: FLAT**
Pre-registered direction: not_down — met
Causal note: Flat volume across a pre/post boundary doesn't prove the duplicate-save fix (chg-2) was neutral — a concurrent traffic shift could mask a real change either direction. Isolating cause would need brew_log_volume compared between the fixed and unfixed builds within the same week (a flag-gated rollout), not a single release cutover.

## brew_log_duplicate_rate

- **Level:** Not measurable. Same gap as in baseline.md — dr-2 returned aggregate weekly counts (data/dr-2.csv), not the client-generated save id needed to compute a duplicate rate, and no follow-up request was ever filed for it.
- **Trend:** N/A — no data collected.
- **Variance / seasonality caveats:** N/A — no data collected.

**VERDICT: DATA GAP**
Pre-registered direction: down — n/a
Causal note: No causal claim is possible without a measurement at all. Before re-attempting, file a new data-request.yaml scoped to the save-id column (see spec/data-request.md) rather than assuming dr-2's aggregate extract can be repurposed.
