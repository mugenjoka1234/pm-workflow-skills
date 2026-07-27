# Report — v0.2.0

## Exec summary

- Tasting notes (chg-1) moved adoption from ~9% to 13.4% of weekly actives — the release's clearest win.
- The duplicate-save fix (chg-2) held brew_log_volume flat, as expected — no regression, no unexplained spike.
- Neither result is causal yet; the pre/post window can't rule out confounds from shipping both changes together.
- One change (chg-5, digest opt-in) shipped without event registration and is not measurable — flagged as a gap, not a result.
- Recommended next step: run exp-1 (prompt-after-brew) to get a causal read on the tasting-note mechanism.

## What shipped

v0.2.0 (2026-07-01, v0.1.0 → v0.2.0) shipped several changes; this excerpt covers the two with completed readouts — see shipped-changes.json for the full change list and metric-proposals.yaml for the two changes still blocked on tracking-plan gaps (chg-5, chg-3).

- **chg-1** — Tasting notes can be attached to any brew log entry (feature).
- **chg-2** — Brew log entries no longer duplicate when saved twice within one second (fix).

## Expected vs observed

| Change | Metric | Expected | Verdict |
|---|---|---|---|
| chg-1 | tasting_note_adoption | up | MOVED |
| chg-2 | brew_log_volume | not_down | FLAT |

## Next actions

- Register `digest_opt_in` in tracking-plan.yaml and backfill so chg-5 becomes measurable (see metric-proposals.yaml gaps).
- Review the second open gap in metric-proposals.yaml (chg-3 — referral_sent is deprecated) before treating this release's proposals as complete.
- Launch exp-1 (experiment-proposal.yaml) to establish a causal link between the tasting-note prompt and retention, rather than relying on the pre/post read above.

## Appendix

- [tracking-plan.yaml](tracking-plan.yaml)
- [shipped-changes.json](shipped-changes.json)
- [metric-proposals.yaml](metric-proposals.yaml)
- [data-request.yaml](data-request.yaml) (dr-1) and [dr-1.meta.yaml](dr-1.meta.yaml)
- [baseline.md](baseline.md)
- [readout.md](readout.md)
- [experiment-proposal.yaml](experiment-proposal.yaml) (exp-1)

<!-- Voice: default professional-concise. A project may supply signals/report-voice.md to override tone. -->
