---
name: measuring-impact
description: Compute pre-ship baselines and post-ship impact readouts from fulfilled data requests — stage 3 of the ship-to-signal loop. Use when the user asks "did it work?", wants a baseline established or an impact analysis/readout of shipped changes, wants pre/post numbers on a release, or when fulfilled data/dr-*.csv files are sitting in a release directory waiting to be read.
---

# measuring-impact

**Reads:** `metric-proposals.yaml` + fulfilled `data/dr-*.csv` → **Writes:** `baseline.md` (baseline mode) or `readout.md` (impact mode) — one mode per invocation, never both → **Gate:** human reads the output of each mode before anything else runs.

## Purpose

Turn fulfilled data into two honest reads. `baseline.md` establishes what each metric normally looks like before a release shipped — its level, trend, and day-to-day noise — so a later reader can tell signal from noise. `readout.md` compares the post-release window against that baseline and renders a verdict per metric. This is stage 3 of the ship-to-signal loop: it reads what `framing-metrics` proposed and what the fulfillment protocol delivered; `publishing-reports` reads what this skill writes.

## Inputs

- **Release dir** — a `signals/releases/<release-id>/` directory containing `metric-proposals.yaml` (produced by `framing-metrics`). If the user names a release-id, use that directory; otherwise the most recently modified one under `signals/releases/`.
- **`data/dr-<id>.csv` + `data/dr-<id>.meta.yaml`** — one pair per data request a proposal in scope depends on (`data_requests[]`), per the fulfillment protocol in `../../spec/data-request.md`. Never query a warehouse directly — these files are the only interface to data (see `../../docs/data-access-guardrails.md`).
- **`baseline.md`**, if it already exists in the release dir — its presence is the mode switch below.

Locate the shared specs relative to this file: `../../spec/readouts.md` (the exact format both output files must match), `../../spec/metric-proposals.md`, `../../spec/data-request.md`, `../../spec/validate.py`.

## Mode selection

- No `baseline.md` in the release dir yet → **baseline mode**. Work only with rows inside each proposal's `window.baseline` — don't let a post-window row sitting in the same CSV leak into this pass.
- `baseline.md` already exists and post-window data is present → **impact mode**.
- Before running either mode, resolve every data request a proposal in scope depends on. If any of them is still `status: open`, **STOP** and list exactly what's outstanding — which request id, which proposal it blocks, and what's needed to fulfill it. This is *waiting*, not a verdict: an `open` request just hasn't come back yet. Reserve the `DATA GAP` verdict for impact mode, for a pre-registered metric whose data was never obtainable at all (no request could be filed, or one was filed and the fulfiller came back with nothing usable) — that's a permanent gap, not something to wait on.

## Baseline mode workflow

For each proposal in `metric-proposals.yaml` whose data requests are fulfilled:

1. **Level** — the metric's value over `window.baseline`, computed by summing the raw numerator/denominator columns across the window and dividing once (not averaging daily ratios) — the aggregate rate is what a reader will compare against later, and averaging per-day ratios first would let a low-volume day distort it.
2. **Trend** — split the baseline window in half by date and compute the same ratio for each half. A pre-existing drift inside the "before" window is exactly what would later inflate or deflate a naive pre/post read, so name it even when it's small.
3. **Variability** — day-to-day (or period-to-period) spread within the window: a rough sense of how much the metric normally bounces around (a plain min/max or standard deviation is enough — see Hard rules), plus any weekday/weekend or other periodic pattern worth knowing about before reading a later delta.
4. **Seasonality / caveats** — anything inside the window that reads as an outlier rather than the norm (a holiday, a known incident, a window edge that straddles the release's own ship date and so isn't cleanly "before"). Name it and say to discount it; don't silently drop it from the numbers above.
5. If a proposal's metric has no real baseline-window data at all — a brand-new capability that didn't exist yet, or a metric whose data-request columns can't actually support it — don't skip the section. Write it anyway and say plainly "not established" and why, citing whatever raw rows do exist as evidence (e.g., the columns for the pre-ship period are structurally zero, not just low). A missing section reads as an oversight; a stated one reads as a fact worth knowing.
6. Cite the source file for every number, `(data/<request-id>.csv)`.
7. **Guardrails**: measured the same way as a primary metric (Level/Trend/Variability, cited). Give it its own `##` section with a full verdict triplet — as `spec/readouts.md`'s golden example does for `brew_log_duplicate_rate` — when it has its own data request and a reading worth a verdict on its own; fold it into the Variance/caveats bullet of the proposal(s) it protects instead when it shares the primary metric's dataset/window and is only there to watch for degradation, not to answer its own question. If the exact same guardrail (same name, event, window) protects more than one proposal in this release, compute it once and reference that computation from each proposal's own bullet rather than repeating the work.
8. Write `<release-dir>/baseline.md` per `../../spec/readouts.md`: one `## <metric name>` section per primary metric, each with Level / Trend / Variance-seasonality-caveats (guardrail notes fold into the last of these, per point 7).
9. Validate: `python3 ../../spec/validate.py <release-dir>/baseline.md`. Fix and re-run until clean — a validation failure means the file doesn't match the schema, not something to wave through.

## Impact mode workflow

For each proposal already covered in `baseline.md`:

1. Recompute Level / Trend / Variance-seasonality-caveats exactly as in baseline mode, but over `window.post` — this is the readout's own per-metric section, standing on its own, not just a diff line.
2. **Compare** the post level against the baseline level: state both numbers plus the absolute and relative change, in language a reader can check by eye — "3.2% → 3.8%, a ~19% relative lift" — before reaching for a verdict word.
3. **Pick a verdict**, honestly:
   - **MOVED** — the post level sits clearly outside the baseline's normal variability (step 3 of baseline mode); state the direction it moved.
   - **FLAT** — the post level sits clearly inside normal baseline variability; nothing to see.
   - **INCONCLUSIVE** — the read can't distinguish a real move from noise (the apparent effect is small relative to variability, ranges overlap, or the sign flips depending on how it's sliced). Say plainly what additional data or duration would narrow it, whether that would even fix the underlying problem (e.g., an observational split has a confound no amount of extra days resolves), and recommend routing to `designing-experiments` for a proper randomized test rather than re-reading the same window longer. This bucket is not limited to pre-vs-post reads: when a proposal's real question is a within-window comparison (one cohort against another, takers against the overall population) and that comparison **was computed** but stays unresolved — noisy, overlapping, or confounded by self-selection — the verdict is INCONCLUSIVE, not a level read. A computed-but-unresolved comparison is exactly what `designing-experiments` exists to settle; reserving "no verdict" for it would silently drop the hand-off.
   - **DATA GAP** — the metric was pre-registered but no usable data was ever obtained for it. Cite the gap note or the meta file explaining why. Not for a request that's merely still `open` — see Mode selection above.
   - **No verdict at all** only for a metric whose proposed comparison could not be computed in any form: no pre-ship baseline exists (step 5 of baseline mode, e.g. a brand-new capability) AND the proposal defines no within-window comparison to compute instead — MOVED/FLAT require a baseline to be outside or inside of, and the data was obtained cleanly so it isn't a DATA GAP either. If a within-window comparison **is** computable (a cohort split, a takers-vs-overall contrast), compute it and give it a real verdict — usually INCONCLUSIVE when it's confounded — rather than falling back to a level read; the level read is for "nothing to compare," never for "the comparison is uncomfortable." Report the post-window level plainly instead, and judge it only against the qualitative expectation named in the proposal's own `rationale` — say explicitly that this is a level judgment, not a statistical verdict, and skip the Verdict/Pre-registered-direction/Causal-note triplet for this metric. State in the section itself how a downstream report should carry this row (e.g. list it in an "Expected vs observed" table as a level read rather than a verdict) — the convention needs to travel with the artifact, not live only in whoever wrote this run's head.
4. **Guardrails**: check the same way as baseline mode (holding, or moved past its `not_down`/`not_up` bound). Give it its own Verdict/Pre-registered-direction/Causal-note triplet when it earned its own section in baseline mode (point 7 there — its own data request, a reading worth a verdict on its own); otherwise fold a plain pass/fail line into the section of the proposal(s) it protects, citing the source — a guardrail sharing its primary's dataset supports that proposal's own narrative rather than telling an independent story.
5. **Gaps with no proposal at all**: `metric-proposals.yaml`'s `gaps[]` entries never became a proposal — no `expected_direction` was ever pre-registered, because `framing-metrics` had nothing measurable to build one on. Still write one `## <change or event name>` section per gap in `readout.md`, for completeness — a reader shouldn't have to cross-reference `metric-proposals.yaml` to learn a shipped change was never measurable at all. `**VERDICT: DATA GAP**`, and since there is genuinely no pre-registered direction to compare, write `Pre-registered direction: none registered — n/a` (a deliberate departure from the usual `<up|down|not_down|not_up>` slot, since none was ever set) — say why in the line itself.
6. For every metric that does get a verdict, write the three required lines exactly per `../../spec/readouts.md`:
   - `**VERDICT: <MOVED|FLAT|INCONCLUSIVE|DATA GAP>**` alone on its own line.
   - `Pre-registered direction: <up|down|not_down|not_up> — <met|not met|n/a>` — direction copied verbatim from `expected_direction` (primary) or `guardrails[].direction` (guardrail); `n/a` in the second slot only alongside `DATA GAP`. For `INCONCLUSIVE`, resist the pull to write `met` just because the point estimate leans the registered way — if the finding can't be told apart from noise, it wasn't met, full stop.
   - `Causal note:` — name the release's other simultaneous changes and any other plausible confounder (seasonality, a concurrent traffic shift) that a bare pre/post comparison cannot rule out, and what would make the finding actually causal (a randomized holdout, a flag-gated rollout, a linked `experiment-proposal.yaml`).
7. Write `<release-dir>/readout.md` per `../../spec/readouts.md`, mirroring `baseline.md`'s metric set section-for-section (every metric in `baseline.md` gets a section here too), plus the gap sections from point 5 that `baseline.md` never had reason to carry (there was nothing to baseline).
8. Validate: `python3 ../../spec/validate.py <release-dir>/readout.md`. Fix and re-run until clean.

## Hard rules

- Arithmetic shown inline must be checkable by eye — sums, means, ratios, percent changes, a min/max or a simple standard deviation. Anything more sophisticated (significance tests, regression, cohort modeling) is out of scope for a readout; if the data seems to call for it, say so and hand off to `designing-experiments` rather than eyeballing a fancier stat.
- Every number cites its source file: `(data/<request-id>.csv)`.
- A pre/post comparison is never presented as causal, full stop — name the confounders (simultaneous changes shipped in the same release, seasonality, concurrent traffic shifts) every time, in the `Causal note:`.
- Never soften a verdict to make it agree with the pre-registered direction. The pre-registered comparison exists to be failed — a MOVED against the expected direction, or a FLAT/INCONCLUSIVE on something everyone hoped would move, gets written down exactly as computed.
- Suspect data (a row gap in what should be a continuous date series, an impossible value like a negative count or a ratio over 100%) gets named in the readout, in plain words — never silently dropped, clamped, or "cleaned" before computing off it.

## Gate

STOP after each mode. Human reads `baseline.md` (or `readout.md`) before the next stage proceeds.
