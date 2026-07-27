# tracking-plan.yaml

## Purpose

`tracking-plan.yaml` is the ground-truth registry of every analytics event a project's instrumentation is expected to emit — one file per project, hand-maintained (or scanner-assisted) rather than generated. It's the reference `shipped-changes.json` checks new event references against (`registered: true`/`false`) and that `metric-proposals.yaml` checks before proposing a metric on an event that doesn't exist, isn't approved, or is on its way out.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1` for this spec. |
| `project` | string | yes | Identifier for the project/repo this plan governs. |
| `events` | list<object> | yes | The set of events this plan knows about. |
| `events[].name` | string | yes | Event name, exactly as it appears in instrumentation calls. |
| `events[].status` | enum: `active` \| `deprecated` \| `proposed` | yes | Lifecycle state. `active` = safe to build metrics on. `deprecated` = still fires but is slated for removal — do not propose new metrics on it (see `metric-proposals.md` gaps). `proposed` = declared but not yet instrumented. |
| `events[].triggers` | list<string> | yes | File paths (optionally `file:line`) where the event fires in the codebase. |
| `events[].properties` | list<string> | yes | Property/column names attached to the event. May be an empty list. |

## Example

```yaml
spec_version: 1
project: brewlog
events:
  - name: signup_completed
    status: active
    triggers: [app/signup.js]
    properties: [steps]
  - name: tasting_note_added
    status: active
    triggers: [app/tasting_notes.js]
    properties: [note_length, rating]
```

Full example: [`spec/examples/tracking-plan.yaml`](examples/tracking-plan.yaml).

## Cross-references

- [`shipped-changes.md`](shipped-changes.md) — `changes[].events_touched[].registered` is computed by looking up each touched event against this file; `false` means tracking-plan drift.
- [`metric-proposals.md`](metric-proposals.md) — proposals should only target `active` events; the `gaps` list exists specifically for proposals blocked on this file (unregistered or `deprecated` events).
