# canned-data

Pre-baked answers standing in for "whoever has warehouse access" (see the
[fulfillment protocol](../../spec/data-request.md#fulfillment-protocol) and
the [data-access guardrails](../../docs/data-access-guardrails.md)) when this
repo's fixture is run end to end. A real fulfiller queries a warehouse; this
fixture's fulfiller is `generate.py` plus a copy/paste. The four CSVs here are
not neutral sample data — every rate, every noise band, and the one metric
with no CSV at all are chosen on purpose so that later skills
(measuring-impact, publishing-reports, designing-experiments) land on specific,
reproducible verdicts. If your own run of the fixture produces a different
verdict than the table below, something upstream changed — that's a bug to
chase, not a shrug.

## Regenerating

```
python3 examples/canned-data/generate.py
```

Stdlib only, `random.seed(42)`, fixed date range — reruns are byte-for-byte
deterministic. The script prints a row count per file when it finishes.

## Windows

- **Release:** v0.2.0 ships 2026-07-01.
- **Baseline window:** 2026-06-01 → 2026-06-30.
- **Post window:** 2026-07-02 → 2026-07-26. **2026-07-01 itself is excluded**
  from every baseline/post comparison in this repo's docs — it's the day all
  five fixture commits land (`build_fixture.sh`), at different times, so
  "the app" on that calendar day is a mix of pre- and post-change code. The
  generator still emits a row for it (so daily series have no date gap); just
  don't cite it as baseline or post.

## CSV → data-request mapping

These are the real `dr-N` / `mp-N` ids — not illustrative. They're what this
repo's own reference run produces when `framing-metrics` drafts
`metric-proposals.yaml` and `data-request.yaml` against this fixture; see
[`examples/worked-loop/`](../worked-loop/) for the actual artifacts and
[`examples/WALKTHROUGH.md`](../WALKTHROUGH.md) for the run that produced
them. `framing-metrics` assigns `dr-N` ids sequentially in the order each
distinct dataset is first needed, which follows `shipped-changes.json`'s
chronological change order — chg-1 contributes two proposals (and so two
data requests) before chg-2's, which is why the ids below don't walk CSV
files in this table's own row order. If a fresh run against this same
fixture lands on different ids, that means the executing agent framed a
metric or grouped a data request differently than this reference run did —
not necessarily wrong, but worth reconciling against `examples/worked-loop/`
before trusting the divergence.

| CSV | Feeds metric | Ships in | dr id (reference run) | Fulfillment target |
|---|---|---|---|---|
| `weekly_tasting_adoption.csv` | `tasting_note_adoption` | chg-1 (tasting notes) | dr-1 | `signals/releases/v0.2.0/data/dr-1.csv` |
| `d7_retention_cohorts.csv` | `d7_retention_tasting_vs_all` — follow-on question on chg-1 (does tasting-note usage correlate with retention?) | chg-1 (tasting notes) | dr-2 | `signals/releases/v0.2.0/data/dr-2.csv` |
| `daily_signup_funnel.csv` | `signup_conversion` | chg-2 (one-step signup) | dr-3 | `signals/releases/v0.2.0/data/dr-3.csv` |
| `daily_brew_logs.csv` | `brew_log_duplicate_rate` (guardrail: `brew_log_volume`, same file) | chg-3 (fix brew dupes) | dr-4 | `signals/releases/v0.2.0/data/dr-4.csv` |
| *(none)* | `digest_opt_in` | chg-4 (digest opt-in) | *(never filed — see "Deliberate gap" below)* | *(none)* |

`signals/releases/v0.2.0/data/...` in the "Fulfillment target" column above
is the same `data/...` path
[`spec/data-request.md`](../../spec/data-request.md#fulfillment-protocol)
writes — that doc's `data/<request-id>.csv` is relative to the release
directory (`signals/releases/<release-id>/`); this table just spells out the
full path since more than one release could exist under `signals/releases/`.

Fulfillment steps for each row that has a CSV (per
[`spec/data-request.md`](../../spec/data-request.md#fulfillment-protocol)):

1. Copy the CSV to `signals/releases/v0.2.0/data/<request-id>.csv` (e.g.
   `daily_signup_funnel.csv` → `signals/releases/v0.2.0/data/dr-3.csv`).
2. Write `signals/releases/v0.2.0/data/<request-id>.meta.yaml` with
   `spec_version`, `request_id`, `fulfilled_at` (ISO 8601), `fulfilled_by`,
   `row_count` (matches the generator's printed count for that file), and
   `caveats` (free text — e.g. note the d7 cohort truncation below when
   fulfilling dr-2). See
   [`spec/examples/dr-1.meta.yaml`](../../spec/examples/dr-1.meta.yaml) for
   the format.
3. Flip that request's `data-request.yaml` `status` from `open` to
   `fulfilled`.

## Designed verdicts

This is what "correct" looks like once measuring-impact reads these files
back out. Bands below are the ones this generator is tuned to hit (see
Verification).

| Metric | Baseline (Jun 1–30) | Post (Jul 2–26) | Verdict |
|---|---|---|---|
| `signup_conversion` | ~3.2% | ~3.8% | **MOVED** (up) |
| `brew_log_duplicate_rate` | ~4.0% | ~0.2% | **MOVED** (down) |
| `tasting_note_adoption` | n/a — feature didn't exist | 14–18% of WAU | **level read** (new capability; nothing to compare against, so neither MOVED nor FLAT applies) |
| `d7_retention_tasting_vs_all` | ~22% overall (Jun cohorts) | tasting-subgroup rate vs. all-users rate overlap — mean gap (~+0.9pp) is small relative to cohort-to-cohort noise (~2.7pp stdev)* | **INCONCLUSIVE** |
| `digest_opt_in` | n/a | n/a | **DATA GAP** |

\* Not the Jul 2–26 post window used by every other row — see "d7 cohort truncation" below. The tasting-vs-all comparison is read over `cohort_date` 2026-07-01→2026-07-19 (the mature cohorts that include a tasting subgroup at all; cohort_date 2026-07-01 is the ship day itself, deliberately included here since a *cohort's* maturity is judged by its own +7-day window, not by the baseline/post cutover).

### Deliberate gap: no `digest_opt_in` file

There is no fifth CSV, on purpose. `chg-4` (digest opt-in) ships
`app/digest.js` calling `track('digest_opt_in', ...)`, but
`signals/tracking-plan.yaml` is never updated to register that event (see
`fixture-stages/05-digest-optin/` — the tracking-plan diff is absent from
that stage's commit). Because the event isn't in the tracking plan,
framing-metrics has nothing to propose a metric against, so no
`data-request.yaml` for it is ever filed, and there is nothing for this
directory to answer. The absence of a CSV *is* the fixture — it's what
produces the **DATA GAP** verdict downstream, not a placeholder waiting to be
filled in.

### d7 cohort truncation

`d7_retention_cohorts.csv` needs 7 full days after `cohort_date` to know
whether a user was retained at d7, and the fixture's data only runs through
2026-07-26. So the last `cohort_date` with a valid, fully-matured d7 read is
**2026-07-19** (`2026-07-26 − 7 days`).

**Decision: the generator stops emitting cohort rows at 2026-07-19.** It does
not emit rows for 2026-07-20 → 2026-07-26 with a null/partial d7 column —
those cohorts simply aren't in the file (49 rows total: 2026-06-01 through
2026-07-19 inclusive). A downstream reader should not need to filter
immature cohorts out; if a row is present, its d7 numbers are final. Note
this in the `dr-2.meta.yaml` `caveats` field when fulfilling (see the
mapping table above — `d7_retention_cohorts.csv` is `dr-2` in this repo's
reference run).

## Verification (bands the generator is tuned to hit)

Computed from the CSVs as committed (aggregate sums, not per-day averages,
except where noted). Band checks are stdlib-only — `csv.DictReader` plus
arithmetic, no dependencies:

| Check | Target band | Actual |
|---|---|---|
| June `signup_conversion` (Σsignups/Σvisitors) | [3.0%, 3.4%] | 3.145% |
| Post `signup_conversion` (Jul 2–26) | [3.6%, 4.0%] | 3.797% |
| June `brew_log_duplicate_rate` (Σduplicates/Σbrews_logged) | [3.5%, 4.5%] | 4.008% |
| Post `brew_log_duplicate_rate` | [0.1%, 0.4%] | 0.192% |
| `tasting_note_adoption`, week of 2026-07-06 | [14%, 18%] | 14.99% |
| `tasting_note_adoption`, week of 2026-07-13 | [14%, 18%] | 16.55% |
| `tasting_note_adoption`, week of 2026-07-20 | [14%, 18%] | 14.78% |
| `tasting_note_adoption`, week of 2026-06-29 (ramp week — not held to the band) | n/a | 8.73% |
| June `d7_retained_all / new_users` mean (30 cohorts) | [20%, 24%] | 22.150% |
| July `d7_retained_tasting − d7_retained_all` gap, mean vs. stdev (19 cohorts, 2026-07-01→07-19) | mean should be small relative to stdev | mean +0.87pp, stdev 2.72pp (individual cohort gaps range −5.0pp to +5.8pp, sign flips in both directions — no clean separation) |

All bands hold. Rerun with `python3 generate.py` (deterministic — see
Regenerating above) plus a short `csv.DictReader` script over the four files
to reproduce this table.
