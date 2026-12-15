# announcement-brief.yaml

## Purpose

`announcement-brief.yaml` is the persistent input brief for `announcing-release` — the narrative facts a git diff can't supply (credits, rollout plan, demo link, why the change matters). Every field is optional; the skill seeds what it can from other artifacts and asks for the rest, then writes confirmed values back here so a later run (pre-release, then launch, against the same release) doesn't re-ask what's already settled.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1`. |
| `release_id` | string | yes | The release this brief belongs to. |
| `title` | string | no | The feature/release name used in the announcement's headline. |
| `why_it_matters` | string | no | Business-impact framing — why this change matters, in plain language. |
| `demo_link` | string | no | A pre-existing hosted recording (Loom, etc.), if the human already has one. Takes priority over any generated demo asset. |
| `rollout` | object | no | Rollout timeline. |
| `rollout.starts` | string (date) | no, required if `rollout` present | Expected/actual release start date. |
| `rollout.ramp` | string | no | Free-text ramp description (e.g. `"over ~2 weeks"`). |
| `plan_gating` | list<object> | no | Features that require a specific plan/bundle. |
| `plan_gating[].feature` | string | yes (within each entry) | The gated feature's name. |
| `plan_gating[].requires` | list<string> | yes (within each entry) | Plan/bundle names that unlock it. |
| `credits` | list<string> | no | People to credit — `@handle` or plain name, whichever the human confirms. |
| `stakeholders` | list<string> | no | Distribution list to FYI in the announcement. |

## Example

```yaml
spec_version: 1
release_id: v0.2.0
title: "Tasting Notes on Brew Logs"
why_it_matters: >
  Brewers can now attach a tasting note to any brew log entry, so what a
  batch actually tasted like sits next to how it was brewed instead of in a
  separate notes app.
demo_link: "https://www.loom.com/share/example"
rollout:
  starts: "2026-07-01"
  ramp: "over ~2 weeks"
plan_gating:
  - feature: "Shared tasting-note collections"
    requires: ["Pro", "Team"]
credits: ["@alex-example", "@sam-example"]
stakeholders: ["@brewlog-team"]
```

Full example: [`spec/examples/announcement-brief.yaml`](examples/announcement-brief.yaml).

## Cross-references

- [`shipped-changes.md`](shipped-changes.md) — `announcing-release` reads `changes[].summary`/`changes[].commits` from this artifact to seed `why_it_matters` and `credits` when the brief doesn't already have them.
- [`metric-proposals.md`](metric-proposals.md) — read in launch mode only, for the announcement's metrics section. Not part of this schema.
- This file is not produced by any earlier `spec_version`-1 pipeline stage skill — it's created and updated by `announcing-release` itself.
