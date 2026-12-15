# metric-proposals.yaml

## Purpose

`metric-proposals.yaml` maps each shipped change to a primary metric and its guardrails — the "what should we watch, and in which direction" step between "what shipped" and "what did we measure." Changes that can't yet be measured (unregistered or deprecated events, missing instrumentation) are recorded under `gaps` instead of being force-fit into a proposal.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1`. |
| `release_id` | string | yes | The release these proposals were drafted against. |
| `proposals` | list<object> | yes | One entry per measurable change. |
| `proposals[].id` | string | yes | Unique identifier (`mp-N`). |
| `proposals[].change_id` | string | yes | The `shipped-changes.json` `changes[].id` this proposal is for. |
| `proposals[].primary_metric` | object | yes | The metric that answers "did this change work." |
| `proposals[].primary_metric.name` | string | yes | Metric name. |
| `proposals[].primary_metric.definition` | string | yes | Plain-English definition, precise enough to compute from raw events. |
| `proposals[].primary_metric.event` | string | yes | The tracking-plan event the metric is computed from. |
| `proposals[].guardrails` | list<object> | yes | Metrics that must not move in the wrong direction as a side effect. May be empty. |
| `proposals[].guardrails[].name` | string | yes | Guardrail metric name. |
| `proposals[].guardrails[].event` | string | yes | Backing event. |
| `proposals[].guardrails[].direction` | enum: `up` \| `down` \| `not_down` \| `not_up` | yes | Acceptable movement for the guardrail. Same value domain as `expected_direction` below. |
| `proposals[].expected_direction` | enum: `up` \| `down` \| `not_down` \| `not_up` | yes | Pre-registered expected movement of `primary_metric`. |
| `proposals[].window` | object | yes | Baseline and post measurement windows. |
| `proposals[].window.baseline` | object `{start, end}` | yes | Baseline window dates. |
| `proposals[].window.post` | object `{start, end}` | yes | Post-release window dates. |
| `proposals[].segment` | string | yes | Population this proposal applies to (e.g. `all_users`). |
| `proposals[].rationale` | string | yes | Why this metric, why this direction — the reasoning a reviewer checks before signing off. |
| `proposals[].data_requests` | list<string> | yes | IDs of `data-request.yaml` documents that will supply the numbers. May be empty if not yet requested. |
| `proposals[].risk_flag` | boolean | no | Set when this proposal is judged risky enough to warrant early experimentation before the full post-window readout — by `framing-metrics`' own judgment (from a matched pre-ship readiness finding) or set/cleared directly by a human. |
| `proposals[].risk_reason` | string | required if `risk_flag` is `true` | Human-readable citation of why — names the specific readiness finding or reasoning that triggered the flag. Never present without `risk_flag: true`. |
| `gaps` | list<object> | yes | Changes that cannot be proposed on yet. May be empty. |
| `gaps[].change_id` | string | yes | The blocked change's id. |
| `gaps[].note` | string | yes | Why it's blocked and what would unblock it. |

## Example

```yaml
spec_version: 1
release_id: v0.2.0
proposals:
  - id: mp-1
    change_id: chg-1
    primary_metric:
      name: tasting_note_adoption
      definition: share of weekly active users adding >=1 tasting note
      event: tasting_note_added
    guardrails:
      - {name: brew_log_volume, event: brew_logged, direction: not_down}
    expected_direction: up
    window:
      baseline: {start: 2026-06-01, end: 2026-06-30}
      post: {start: 2026-07-02, end: 2026-07-26}
    segment: all_users
    rationale: >
      New capability; success is adoption into the weekly habit, not raw event volume.
    data_requests: [dr-1]
gaps:
  - change_id: chg-5
    note: >
      digest_opt_in is instrumented in app/digest.js but absent from tracking-plan.yaml;
      register it and backfill before this change is measurable.
```

Full example (two `proposals[]`, two `gaps[]`, one of the two carrying `risk_flag`/`risk_reason` to illustrate the optional field pair): [`spec/examples/metric-proposals.yaml`](examples/metric-proposals.yaml).

## Cross-references

- [`shipped-changes.md`](shipped-changes.md) — `change_id` / `gaps[].change_id` point into `changes[].id`.
- [`tracking-plan.md`](tracking-plan.md) — referenced events must resolve there; `gaps` exists for when they don't (or are `deprecated`).
- [`data-request.md`](data-request.md) — `data_requests` lists the requests that will supply baseline/post numbers.
- [`readouts.md`](readouts.md) — `expected_direction` becomes the `Pre-registered direction` line in `readout.md`.
- [`experiment-proposal.md`](experiment-proposal.md) — its `proposal_id` field points back to `proposals[].id` here.
