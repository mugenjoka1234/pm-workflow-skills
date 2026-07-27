# Report — v0.2.0

## Exec summary

- Signup conversion (chg-2) MOVED: 3.15% → 3.80%, a ~20.7% relative lift — met, and traffic volume held steady alongside it.
- Brew-log duplicate rate (chg-3) MOVED: 4.01% → 0.19%, a ~95.2% relative drop — met, with volume flat, so the fix looks targeted rather than suppressive.
- Tasting-note retention lift (chg-1, d7_retention_tasting_vs_all) is INCONCLUSIVE — not met: the observed gap (+0.87pp) is dwarfed by cohort-to-cohort noise (stdev ~2.72pp), and it's an observational (self-selected), not causal, comparison either way.
- Tasting-note adoption (chg-1) has no baseline to render a verdict against — it's a brand-new capability — but the level read is healthy: ~15–16.5% of weekly active users add a note most weeks.
- Weekly digest opt-in (chg-4) is a DATA GAP: the event fires but was never registered in the tracking plan, so it isn't measurable this release.

## What shipped

v0.2.0 (2026-07-01, `v0.1.0` → `v0.2.0`) shipped four changes:

- **chg-1** — feature — Users can now attach a tasting note to a brew log entry via a new "Tasting notes" section; notes are saved with their character count.
- **chg-2** — feature — Signup collapsed from a two-step wizard (email step, then password step) to a single one-step form.
- **chg-3** — fix — Fixed a bug where a timed brew that was also manually saved logged `brew_logged` twice; a dedupe guard now suppresses the second log.
- **chg-4** — feature — Added a weekly digest opt-in checkbox; opting in fires a `digest_opt_in` event.

Excluded as low-signal: `chore: bump build tooling` — dependency version bump only, no behavior change.

## Expected vs observed

| Change | Metric | Expected | Verdict |
|---|---|---|---|
| chg-1 | tasting_note_adoption | up | level read (no baseline) — ~15–16.5% of WAU/week |
| chg-1 | d7_retention_tasting_vs_all | up | INCONCLUSIVE |
| chg-2 | signup_conversion | up | MOVED |
| chg-3 | brew_log_duplicate_rate | down | MOVED |
| chg-4 | digest_opt_in | none registered | DATA GAP |

## Next actions

- Route `d7_retention_tasting_vs_all` to designing-experiments for a randomized test (e.g., a prompt-after-brew nudge run against a randomized holdout) — the observed gap (+0.87pp) is small relative to cohort-to-cohort noise (stdev ~2.72pp, individual gaps ranging −5.0pp to +5.8pp with sign flips throughout), and the self-selection problem isn't one that more post weeks of the same observational cohorts would fix.
- Register `digest_opt_in` in `signals/tracking-plan.yaml` (status: active, with its trigger and properties) so a data request can be filed for chg-4 in a future release — see `metric-proposals.yaml`'s gap note.

## Appendix

- [release-notes.md](release-notes.md)
- [shipped-changes.json](shipped-changes.json)
- [metric-proposals.yaml](metric-proposals.yaml)
- [data-requests/dr-1.yaml](data-requests/dr-1.yaml) + [data/dr-1.csv](data/dr-1.csv) / [data/dr-1.meta.yaml](data/dr-1.meta.yaml) — tasting_note_adoption
- [data-requests/dr-2.yaml](data-requests/dr-2.yaml) + [data/dr-2.csv](data/dr-2.csv) / [data/dr-2.meta.yaml](data/dr-2.meta.yaml) — d7_retention_tasting_vs_all
- [data-requests/dr-3.yaml](data-requests/dr-3.yaml) + [data/dr-3.csv](data/dr-3.csv) / [data/dr-3.meta.yaml](data/dr-3.meta.yaml) — signup_conversion
- [data-requests/dr-4.yaml](data-requests/dr-4.yaml) + [data/dr-4.csv](data/dr-4.csv) / [data/dr-4.meta.yaml](data/dr-4.meta.yaml) — brew_log_duplicate_rate / brew_log_volume guardrail
- [baseline.md](baseline.md)
- [readout.md](readout.md)
- [../../tracking-plan.yaml](../../tracking-plan.yaml)

<!-- Voice: default professional-concise. No signals/report-voice.md was present for this project. -->
