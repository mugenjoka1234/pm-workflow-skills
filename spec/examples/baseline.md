# Baseline — v0.2.0

## tasting_note_adoption

- **Level:** ~9% of weekly active users added at least one tasting note in the four weeks before v0.2.0 shipped (2026-06-01 → 2026-06-30) (data/dr-1.csv).
- **Trend:** Flat week over week across the baseline window — no pre-existing upward drift that would confound a post-release read (data/dr-1.csv).
- **Variance / seasonality caveats:** wau dips ~6% in the week of 2026-06-15 (a US holiday week); treat that week as an outlier rather than a trend break (data/dr-1.csv).

## brew_log_volume

- **Level:** ~4.1 brew_logged events per weekly active user, averaged across the baseline window (data/dr-2.csv).
- **Trend:** Stable; the duplicate-save bug fixed in chg-2 was additive (extra rows), not lossy, so it does not appear to have depressed the baseline volume figure (data/dr-2.csv).
- **Variance / seasonality caveats:** Weekend brewing sessions run ~20% higher than weekdays; compare like windows (Mon–Sun) when reading any post-release delta (data/dr-2.csv).

## brew_log_duplicate_rate

- **Level:** Not established. dr-2's extract returns aggregate weekly `brew_logged` counts only; computing a duplicate rate needs the client-generated save id per row, which was never part of dr-2's requested columns.
- **Trend:** Not established, same reason.
- **Variance / seasonality caveats:** None available yet. A dedicated data request scoped to the save-id column (see `spec/data-request.md`) would be needed before this metric can be baselined at all.
