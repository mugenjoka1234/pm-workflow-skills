# baseline.md / readout.md

## Purpose

`baseline.md` and `readout.md` are the human-readable measurement artifacts: `baseline.md` establishes pre-change level/trend/variance per metric so a later reader can tell signal from noise, and `readout.md` reports the same shape for the post-change window and adds a verdict. Both are markdown, not YAML/JSON — the `spec_version: 1` requirement (which applies to YAML/JSON artifacts) does not apply to these two files.

## Shared structure

Both files are organized as one `##` section per metric under a single `#` title. Every number cited in either file must be attributed to its source data file inline, in the form `(data/<request-id>.csv)` — e.g. `(data/dr-1.csv)`.

### `baseline.md`

| Section | Required | Content |
|---|---|---|
| `# Baseline — <release_id>` | yes | Title, one per file. |
| `## <metric name>` | yes, one per metric being baselined | Per-metric subsection. |
| — Level | yes | Current/pre-change value, cited. |
| — Trend | yes | Direction/stability over the baseline window, cited. |
| — Variance / seasonality caveats | yes | Anything that would make a naive pre/post read misleading (holidays, day-of-week effects, known outlier weeks), cited. |

### `readout.md`

Same per-metric shape as `baseline.md` (Level / Trend / Variance caveats, each cited), plus three additional lines per metric, **in this exact format**:

1. **Verdict line** — a bold line, alone on its own line, matching exactly:

   ```
   ^\*\*VERDICT: (MOVED|FLAT|INCONCLUSIVE|DATA GAP)\*\*
   ```

   i.e. literally `**VERDICT: MOVED**`, `**VERDICT: FLAT**`, `**VERDICT: INCONCLUSIVE**`, or `**VERDICT: DATA GAP**` — at line start, nothing else on the line.

2. **Pre-registered direction line**, in this exact format:

   ```
   Pre-registered direction: <up|down|not_down|not_up> — <met|not met|n/a>
   ```

   The `<up|down|not_down|not_up>` value is copied verbatim from `metric-proposals.yaml`'s `expected_direction` (for the primary metric) or `guardrails[].direction` (for a guardrail metric). `n/a` is only valid alongside a `DATA GAP` verdict, where there's no observed direction to compare against.

3. **Causal note line**, starting with `Causal note:` — a plain-English reminder that a pre/post comparison is never causal, plus what *would* make it causal (a randomized holdout, a flag-gated rollout, a linked experiment in `experiment-proposal.yaml`).

## Level read (no verdict)

A metric with no real baseline to compare against — most often a brand-new capability that didn't exist before the change shipped — still gets a normal `## <metric name>` section (Level / Trend / Variance, each cited), but the verdict triplet above does not apply: there's no baseline for MOVED/FLAT to sit outside or inside of, and the data was obtained cleanly, so it isn't `DATA GAP` either. In place of the triplet, write:

```
**No verdict rendered.** <why no baseline exists, judged only against the proposal's own `rationale`>

Downstream: <how publishing-reports's Expected vs observed table should render this row>
```

No `Pre-registered direction:` or `Causal note:` line — a comparison that was never structurally possible doesn't get either. See [`../skills/measuring-impact/SKILL.md`](../skills/measuring-impact/SKILL.md)'s impact-mode step 3, and `tasting_note_adoption` in [`../examples/worked-loop/releases/v0.2.0/readout.md`](../examples/worked-loop/releases/v0.2.0/readout.md).

## Gap sections

A change that shipped but never became a metric proposal — a `metric-proposals.yaml` `gaps[]` entry, because `framing-metrics` had nothing measurable to build one on — still gets a `## <change or event name>` section in `readout.md`, so a reader isn't forced to cross-reference `metric-proposals.yaml` to learn a shipped change was never measurable. Verdict is always `**VERDICT: DATA GAP**`. Because no `expected_direction` was ever pre-registered, the direction line reads:

```
Pre-registered direction: none registered — n/a
```

— a deliberate departure from the usual `<up|down|not_down|not_up>` value in the first slot, since none was ever set. Followed by the usual `Causal note:` and a `Downstream:` sentence stating how the row should read in `report.md`. See `digest_opt_in` in [`../examples/worked-loop/releases/v0.2.0/readout.md`](../examples/worked-loop/releases/v0.2.0/readout.md).

## Guardrail folding

A guardrail is measured the same way as a primary metric (Level/Trend/Variance, cited), but doesn't always earn its own `##` section:

- **Folds into the primary's caveats** when it shares the primary metric's dataset and window and exists only to watch for degradation, not to answer a question of its own — a held/moved note inside that proposal's Variance/seasonality-caveats bullet. If the identical guardrail (same name, event, window) protects more than one proposal in a release, compute it once and reference that computation from each proposal's bullet rather than repeating the work. See `brew_log_volume` in [`../examples/worked-loop/releases/v0.2.0/baseline.md`](../examples/worked-loop/releases/v0.2.0/baseline.md) and `readout.md`, folded into `tasting_note_adoption`, `signup_conversion`, and `brew_log_duplicate_rate` — all three proposals list it as a guardrail in `metric-proposals.yaml`, all sharing `data/dr-4.csv` — computed once and referenced rather than repeated.
- **Gets its own `## <guardrail>` section**, with the full Level/Trend/Variance-plus-verdict-triplet shape, when it has its own data request, or its reading is worth a verdict in its own right regardless of dataset overlap — including the case where a shared dataset turns out not to actually support computing it at all, which is itself a finding worth its own callout rather than a caveat aside. See `brew_log_duplicate_rate` in this spec's golden example, [`examples/baseline.md`](examples/baseline.md) / [`examples/readout.md`](examples/readout.md).

## Example

Full examples: [`spec/examples/baseline.md`](examples/baseline.md), [`spec/examples/readout.md`](examples/readout.md). Excerpt from `readout.md`:

```markdown
## tasting_note_adoption

- **Level:** 13.4% of weekly active users added at least one tasting note in the post window (data/dr-1.csv).
- **Trend:** Adoption climbs steadily across the post window ... (data/dr-1.csv).
- **Variance / seasonality caveats:** The post window excludes the 2026-06-15 holiday-week outlier ... (data/dr-1.csv).

**VERDICT: MOVED**
Pre-registered direction: up — met
Causal note: This is a pre/post comparison, not a causal claim — ...
```

## Cross-references

- [`data-request.md`](data-request.md) — every citation resolves to a `data/<id>.csv` produced by that protocol.
- [`metric-proposals.md`](metric-proposals.md) — source of `expected_direction`/`direction` for the pre-registered direction line.
- [`experiment-proposal.md`](experiment-proposal.md) — the causal note's "what would make this causal" typically points here.
- [`report.md`](report.md) — readout verdicts feed the "Expected vs observed" table.
