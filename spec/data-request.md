# data-request.yaml

## Purpose

`data-request.yaml` is a structured ask from a metric proposal to whoever has warehouse access — precise enough that fulfillment doesn't require re-deriving intent from prose. Skills never query data directly (see [`docs/data-access-guardrails.md`](../docs/data-access-guardrails.md)); this file, plus its fulfillment artifacts, is the entire interface across that boundary.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1`. |
| `id` | string | yes | Unique identifier (`dr-N`). |
| `proposal_id` | string | yes | The `metric-proposals.yaml` `proposals[].id` this request serves. |
| `needs` | object | yes | The shape of the data being asked for. |
| `needs.events` | list<string> | yes | Tracking-plan events the numbers should be derived from. |
| `needs.grain` | string | yes | Aggregation grain (e.g. `weekly`, `daily`). |
| `needs.columns` | list<string> | yes | Exact column names expected in the returned data. |
| `needs.window` | object `{start, end}` | yes | Full date range to pull, spanning both baseline and post. |
| `needs.filters` | list<string> | yes | Any filter conditions (segment, platform, etc.). May be empty. |
| `needs.comparison` | string | yes | How the requester intends to use the data (e.g. `baseline_vs_post`). |
| `return_format` | string | yes | Format the fulfiller should return the data in (e.g. `csv`). |
| `status` | enum: `open` \| `fulfilled` | yes | Request lifecycle. Starts `open`; flips to `fulfilled` per the protocol below. |

## Example

```yaml
spec_version: 1
id: dr-1
proposal_id: mp-1
needs:
  events: [tasting_note_added]
  grain: weekly
  columns: [week_start, wau, tasting_note_users]
  window: {start: 2026-06-01, end: 2026-07-26}
  filters: []
  comparison: baseline_vs_post
return_format: csv
status: open
```

Full example: [`spec/examples/data-request.yaml`](examples/data-request.yaml).

## Fulfillment protocol

Fulfilling a request is a human/external step — see the "Data fetch is external" design principle in the root [`README.md`](../README.md). The fulfiller:

1. Runs the query against the warehouse, following the guardrails in [`docs/data-access-guardrails.md`](../docs/data-access-guardrails.md).
2. Writes the result to `data/<request-id>.csv`.
3. Writes fulfillment metadata to `data/<request-id>.meta.yaml`:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1`. |
| `request_id` | string | yes | The `data-request.yaml` `id` this fulfills. |
| `fulfilled_at` | datetime (ISO 8601) | yes | When the query was run. |
| `fulfilled_by` | string | yes | Who or what ran it. |
| `row_count` | integer | yes | Row count of the returned CSV, for a quick sanity check. |
| `caveats` | string | yes | Free-text notes for a downstream reader (partial weeks, source table, role used). May be an empty string. |

4. Flips the corresponding `data-request.yaml`'s `status` to `fulfilled`.

Example fulfillment metadata: [`spec/examples/dr-1.meta.yaml`](examples/dr-1.meta.yaml). In a real run this file lives at `data/dr-1.meta.yaml` alongside `data/dr-1.csv`; it's included under `spec/examples/` purely as a format reference. It is not required to be in lockstep with `spec/examples/data-request.yaml`, which is deliberately left in its normative `status: open` state to match this doc's inline example above.

## Cross-references

- [`metric-proposals.md`](metric-proposals.md) — `data_requests[]` there lists these ids.
- [`readouts.md`](readouts.md) — every number in `baseline.md`/`readout.md` cites `(data/<request-id>.csv)`.
- [`docs/data-access-guardrails.md`](../docs/data-access-guardrails.md) — the controls the fulfiller should apply before writing `data/<request-id>.csv`.
