# worked-loop

Reference output: the `signals/` tree produced by running the ship-to-signal loop once, start to finish, against the `brewlog` fixture — see [`../WALKTHROUGH.md`](../WALKTHROUGH.md) for the exact commands that produced it.

| File(s) | Produced by |
|---|---|
| `tracking-plan.yaml` | the fixture itself (`build_fixture.sh`), not a skill |
| `releases/v0.2.0/shipped-changes.json`, `release-notes.md` | `writing-release-notes` |
| `releases/v0.2.0/metric-proposals.yaml`, `data-requests/dr-*.yaml` | `framing-metrics` |
| `releases/v0.2.0/data/dr-*.csv`, `data/dr-*.meta.yaml` | fulfillment protocol (human, copied from `canned-data/`) |
| `releases/v0.2.0/baseline.md`, `readout.md` | `measuring-impact` (baseline mode, then impact mode) |
| `releases/v0.2.0/report.md` | `publishing-reports` |
| `releases/v0.2.0/experiments/exp-1.yaml`, `exp-1-brief.md` | `designing-experiments` |
