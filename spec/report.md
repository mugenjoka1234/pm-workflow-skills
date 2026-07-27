# report.md

## Purpose

`report.md` is the release-level synthesis — what shipped, what was expected, what was observed, and what to do next — written for a reader who won't open every sibling artifact. It's produced by `publishing-reports` once readouts exist, and is the artifact most likely to leave the pipeline entirely (Slack, email, wiki).

## Structure

Markdown, not YAML/JSON — the `spec_version: 1` requirement does not apply here.

| Section | Required | Content |
|---|---|---|
| Exec summary | yes | ≤5 bullets. The whole report in one glance. |
| What shipped | yes | Human summary of the release, drawn from `shipped-changes.json`. |
| Expected vs observed | yes | Table with columns: change / metric / expected / verdict. One row per `## ` section in `readout.md` — including gap sections (a `metric-proposals.yaml` `gaps[]` entry that never became a proposal) and level-read sections that carry no verdict triplet. For those two cases the verdict column carries the section's own `Downstream:` rendering rather than a computed verdict word (see [`readouts.md`](readouts.md)'s "Level read" and "Gap sections"). |
| Next actions | yes | What happens next — gaps to close, experiments to run, follow-ups. |
| Appendix | yes | Links to every sibling artifact for this release (`tracking-plan.yaml`, `shipped-changes.json`, `metric-proposals.yaml`, each `data-request.yaml`/`.meta.yaml`, `baseline.md`, `readout.md`, any `experiment-proposal.yaml`). |

An optional voice file, `signals/report-voice.md`, overrides tone for a given project. Default tone is professional-concise if no voice file is present.

## Example

Full example: [`spec/examples/report.md`](examples/report.md). Excerpt:

```markdown
## Expected vs observed

| Change | Metric | Expected | Verdict |
|---|---|---|---|
| chg-1 | tasting_note_adoption | up | MOVED |
| chg-2 | brew_log_volume | not_down | FLAT |
```

## Cross-references

- [`tracking-plan.md`](tracking-plan.md) — linked from the Appendix as the release's tracking-plan snapshot.
- [`shipped-changes.md`](shipped-changes.md) — source for "What shipped."
- [`metric-proposals.md`](metric-proposals.md) — source for the "expected" column.
- [`data-request.md`](data-request.md) — linked from the Appendix (`data-request.yaml`/`.meta.yaml`); also the source of the `data/<id>.csv` citations embedded in the readouts referenced here.
- [`readouts.md`](readouts.md) — source for the "verdict" column.
- [`experiment-proposal.md`](experiment-proposal.md) — typically cited in "Next actions."
