# shipped-changes.json

## Purpose

`shipped-changes.json` is the machine-readable record of what a release actually shipped — one file per release, produced by the `writing-release-notes` skill from git history (commits, diffs, PR metadata). It's the upstream input every later stage reads: `framing-metrics` proposes a metric (or logs a gap) per `changes[]` entry, and low-confidence inferences are flagged in `uncertainty` for human review rather than silently guessed.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1`. |
| `release_id` | string | yes | Human-readable release identifier (tag or version string). |
| `window` | object | yes | The ref range and calendar dates this release covers. |
| `window.from_ref` | string | yes | Git ref the release started from. |
| `window.to_ref` | string | yes | Git ref the release ends at. |
| `window.start` | date (`YYYY-MM-DD`) | yes | Calendar start date. |
| `window.end` | date (`YYYY-MM-DD`) | yes | Calendar end date. |
| `changes` | list<object> | yes | Individual shipped changes extracted from the diff. |
| `changes[].id` | string | yes | Unique identifier within this release (`chg-N`). |
| `changes[].summary` | string | yes | One-line, human-readable description of what changed. |
| `changes[].type` | enum: `feature` \| `fix` \| `infra` \| `experiment` | yes | Classification of the change. |
| `changes[].commits` | list<string> | yes | Commit SHAs implementing this change. |
| `changes[].surfaces` | list<string> | yes | Product surfaces touched (free text, e.g. `"brew log"`). |
| `changes[].events_touched` | list<object> | yes | Analytics events referenced in this change's diff. May be empty. |
| `changes[].events_touched[].name` | string | yes | Event name. |
| `changes[].events_touched[].registered` | boolean | yes | Whether `name` exists in `tracking-plan.yaml`. `false` = tracking-plan drift — the event fires but isn't declared. |
| `changes[].flags_touched` | list<string> | yes | Feature-flag identifiers referenced in the diff. May be empty. |
| `changes[].uncertainty` | list<string> | yes | Free-text notes flagging low-confidence inferences (guessed `type`, ambiguous surface, etc.) for human review. May be empty. |
| `excluded` | object | yes | Commits considered but filtered out as not release-note-worthy. |
| `excluded.low_signal_commits` | list<object> | yes | The filtered commits. |
| `excluded.low_signal_commits[].sha` | string | yes | Commit SHA. |
| `excluded.low_signal_commits[].subject` | string | yes | Commit subject line. |

## Example

```json
{
  "spec_version": 1,
  "release_id": "v0.2.0",
  "window": {"from_ref": "v0.1.0", "to_ref": "v0.2.0", "start": "2026-07-01", "end": "2026-07-01"},
  "changes": [
    {
      "id": "chg-1",
      "summary": "Tasting notes can be attached to any brew log entry",
      "type": "feature",
      "commits": ["abc1234"],
      "surfaces": ["brew log"],
      "events_touched": [{"name": "tasting_note_added", "registered": true}],
      "flags_touched": [],
      "uncertainty": []
    }
  ],
  "excluded": {"low_signal_commits": [{"sha": "def5678", "subject": "chore: bump build tooling"}]}
}
```

`registered: false` means the event appears in the diff but not in `tracking-plan.yaml` — tracking-plan drift.

Full example (two `changes[]` entries): [`spec/examples/shipped-changes.json`](examples/shipped-changes.json).

## Cross-references

- [`tracking-plan.md`](tracking-plan.md) — source of truth for `events_touched[].registered`.
- [`metric-proposals.md`](metric-proposals.md) — one proposal (or one gap) per `changes[]` entry.
- [`report.md`](report.md) — the "What shipped" section summarizes `changes[]`.
