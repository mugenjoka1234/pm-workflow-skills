# experiment-proposal.yaml

## Purpose

`experiment-proposal.yaml` is a pre-registered experiment design — hypothesis, variants, metrics, and a power/decision rule — written when a pre/post readout isn't enough to establish causation (see `readouts.md`'s Causal note). It's the handoff artifact between `framing-metrics`/`measuring-impact` and `designing-experiments`/`running-ship-to-signal`: the design goes in before data collection starts, and the decision rule is fixed in advance so results can't be rationalized after the fact.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec_version` | integer | yes | Schema version. Always `1`. |
| `id` | string | yes | Unique identifier (`exp-N`). |
| `proposal_id` | string | yes | The `metric-proposals.yaml` `proposals[].id` this experiment follows up on. |
| `hypothesis` | string | yes | The causal claim being tested, and why. |
| `variants` | list<object> | yes | At least two: what's being compared. |
| `variants[].name` | string | yes | Variant identifier (e.g. `control`). |
| `variants[].description` | string | yes | What the variant does. |
| `primary_metric` | object `{name, event}` | yes | The metric the experiment is powered to detect a change in. |
| `guardrail_metrics` | list<object> | yes | Metrics that must not degrade during the experiment. May be empty. |
| `guardrail_metrics[].name` | string | yes | Guardrail metric name. |
| `guardrail_metrics[].event` | string | yes | Backing event. |
| `guardrail_metrics[].direction` | enum: `up` \| `down` \| `not_down` \| `not_up` | yes | Acceptable movement. |
| `power` | object | yes | Power analysis inputs and outputs. |
| `power.baseline_rate` | float | yes | Current rate of `primary_metric` (input). |
| `power.mde_relative` | float | yes | Minimum detectable effect, relative (input). |
| `power.alpha` | float | yes | Significance threshold (input). |
| `power.power` | float | yes | Target statistical power (input). |
| `power.n_per_arm` | integer | yes | Sample size per arm. Computed by `power_calc.py` — must equal that script's output for the stated inputs above; `0` is a placeholder before the script has been run. |
| `power.est_duration_days` | integer | yes | Estimated days to reach `n_per_arm`. Same `power_calc.py` provenance and placeholder rule as `n_per_arm`. |
| `decision_rule` | string | yes | The pre-registered rule for ship/kill, fixed before data collection. |

## Example

```yaml
spec_version: 1
id: exp-1
proposal_id: mp-1
hypothesis: >
  Prompting for a tasting note right after brew completion increases d7 retention
  of new brewers by making the log personally valuable.
variants:
  - {name: control, description: no prompt}
  - {name: prompt-after-brew, description: one-tap tasting note prompt on brew completion}
primary_metric: {name: d7_retention_new_brewers, event: brew_logged}
guardrail_metrics:
  - {name: brews_per_user, event: brew_logged, direction: not_down}
power:
  baseline_rate: 0.22
  mde_relative: 0.10
  alpha: 0.05
  power: 0.8
  n_per_arm: 0
  est_duration_days: 0
decision_rule: >
  Ship if primary significant at alpha with guardrails not degraded; kill otherwise.
  Registered before data collection.
```

(`n_per_arm`/`est_duration_days` filled by `power_calc.py`; the doc's rule is that they must equal that script's output for the stated inputs.)

Full example (two `guardrail_metrics[]`): [`spec/examples/experiment-proposal.yaml`](examples/experiment-proposal.yaml).

## Cross-references

- [`metric-proposals.md`](metric-proposals.md) — `proposal_id` points back to a proposal; `primary_metric`/`guardrail_metrics` are typically drawn from it.
- [`readouts.md`](readouts.md) — experiments exist to answer what a `readout.md` Causal note flags as unresolved.
- [`report.md`](report.md) — experiment status/results feed "Next actions."
