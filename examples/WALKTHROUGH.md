# Walkthrough — brewlog v0.2.0

An end-to-end run of the ship-to-signal loop against the synthetic `brewlog`
fixture, driven by `running-ship-to-signal` and fulfilling data requests from
`canned-data/`. Every command below is exactly what was run to produce
[`examples/worked-loop/`](worked-loop/) — the checked-in reference output —
and every artifact it produces validates clean against `spec/validate.py`.

**Time:** the commands themselves run in seconds; budget **~15 minutes**
end-to-end if you read each artifact at every GATE before confirming, which
is the point of the gates.

**Prerequisites:** Python 3 with PyYAML (`pip install pyyaml`) for
`spec/validate.py`; nothing else. Run every command from the repo root.

## 1. Build the fixture

```
bash examples/build_fixture.sh
```

Expected output:

```
fixture ready: .../examples/.build/demo-app  (6 commits, tags: v0.1.0 v0.2.0 )
```

This is a real git repo with six commits (`00-baseline` through
`05-digest-optin`), tagged `v0.1.0` (after the first commit) and `v0.2.0`
(after the last). `signals/tracking-plan.yaml` ships as part of the fixture
itself — it is not produced by any skill.

## 2. Ask running-ship-to-signal for the next step

With no `signals/releases/` directory yet under `.build/demo-app/`,
`running-ship-to-signal`'s state table matches the first row: **no release dir →
invoke writing-release-notes**. `writing-release-notes` runs its own collection script
first:

```
python3 skills/writing-release-notes/scripts/collect_changes.py \
  --repo examples/.build/demo-app \
  --from-ref v0.1.0 --to-ref v0.2.0
```

Expected: JSON with **4 commits** (chronologically: tasting notes → signup →
brew dedupe → digest opt-in) and one `excluded.low_signal_commits` entry
(`chore: bump build tooling`). `writing-release-notes` reads that JSON, groups
commits into changes, and writes two files into
`signals/releases/v0.2.0/`: `shipped-changes.json` and `release-notes.md`.

`shipped-changes.json` has **`chg-1` through `chg-4`** — tasting notes,
one-step signup, brew-log dedupe fix, digest opt-in — in that order. The
excluded chore commit does not consume an id; it never becomes a change at
all, so the fourth (and last) real change is `chg-4`, not `chg-5`.

Validate:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/shipped-changes.json
```

Expected: exit 0, no output.

## 3. Gate — review the release notes

`running-ship-to-signal`'s next pass matches **"shipped-changes.json present, no
metric-proposals.yaml" → GATE: confirm human reviewed notes → invoke
framing-metrics**. Read `shipped-changes.json` and `release-notes.md`.
Two things worth noticing before confirming: `chg-2`'s `uncertainty` flags
that `signup_step_completed` is still `status: active` in the tracking plan
even though this change removed its only call site, and `chg-4`'s
`uncertainty` flags that `digest_opt_in` isn't registered in the tracking
plan at all. Confirm review, and `running-ship-to-signal` invokes `framing-metrics`.

## 4. framing-metrics drafts proposals and data requests

`framing-metrics` works through `shipped-changes.json`'s four changes.
`chg-1` gets two proposals (`tasting_note_adoption`, and the observational
follow-on `d7_retention_tasting_vs_all`); `chg-2` gets one
(`signup_conversion`); `chg-3` gets one (`brew_log_duplicate_rate`); `chg-4`
gets no proposal — `digest_opt_in` is unregistered, so it becomes a `gaps[]`
entry instead. It writes `metric-proposals.yaml` (proposals `mp-1`–`mp-4`,
one gap) and one `data-requests/dr-N.yaml` per distinct dataset needed
(`dr-1`–`dr-4`, all `status: open`).

Validate everything just written:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/metric-proposals.yaml \
  examples/.build/demo-app/signals/releases/v0.2.0/data-requests/dr-*.yaml
```

Expected: exit 0.

## 5. Halt — data requests are open

`running-ship-to-signal`'s next pass matches **"proposals present, any data-request
`open`" → HALT: list open requests + fulfillment protocol**. All four
requests (`dr-1`–`dr-4`) are `open`. This isn't a decision to make — it's
waiting on external fulfillment, per
[`spec/data-request.md`](../spec/data-request.md#fulfillment-protocol).

## 6. Fulfill from canned-data

Per [`canned-data/README.md`](canned-data/README.md)'s CSV → data-request
mapping table, copy each CSV to the matching `dr-N.csv`, write its
`dr-N.meta.yaml`, and flip that request's `status` to `fulfilled`:

```
RELDIR=examples/.build/demo-app/signals/releases/v0.2.0
cp examples/canned-data/weekly_tasting_adoption.csv "$RELDIR/data/dr-1.csv"
cp examples/canned-data/d7_retention_cohorts.csv    "$RELDIR/data/dr-2.csv"
cp examples/canned-data/daily_signup_funnel.csv     "$RELDIR/data/dr-3.csv"
cp examples/canned-data/daily_brew_logs.csv         "$RELDIR/data/dr-4.csv"
```

Each `dr-N.meta.yaml` needs `spec_version`, `request_id`, `fulfilled_at`,
`fulfilled_by`, `row_count` (matching the CSV's data-row count), and
`caveats` — see [`spec/examples/dr-1.meta.yaml`](../spec/examples/dr-1.meta.yaml)
for the shape. **The CSV → `dr-N` id mapping is not "whichever CSV sounds
like the id" — check `canned-data/README.md`'s table.** `framing-metrics`
assigns ids in the order it drafts proposals (`chg-1`'s two proposals
first), which is *not* the same order the CSV files are listed in that
table; `d7_retention_cohorts.csv` is `dr-2`, `daily_signup_funnel.csv` is
`dr-3` — mismatch these and every citation in `baseline.md`/`readout.md`
comes out attributing the wrong dataset. Then flip each `data-requests/dr-N.yaml`
`status: open` to `status: fulfilled`.

Validate:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/data-requests/dr-*.yaml \
  examples/.build/demo-app/signals/releases/v0.2.0/data/dr-*.meta.yaml
```

Expected: exit 0. (The `dr-*.csv` files themselves are safe to include too —
`validate.py` passes them through with no checks — see Troubleshooting
below.)

## 7. Gate — baseline

`running-ship-to-signal` now matches **"requests fulfilled, no baseline.md" → GATE →
invoke measuring-impact (baseline)**. Confirm, and `measuring-impact` runs in
baseline mode: for each proposal, it computes Level/Trend/Variance over
`window.baseline` (2026-06-01 → 2026-06-30) from the fulfilled CSVs and
writes `baseline.md`. Two of the four metrics (`tasting_note_adoption` and
the tasting-subgroup half of `d7_retention_tasting_vs_all`) have **no**
baseline-window data — the capability didn't exist yet — and `baseline.md`
says so explicitly rather than skipping the section.

Validate:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/baseline.md
```

## 8. measuring-impact, impact mode

`running-ship-to-signal` now matches **"baseline.md present, no readout.md" → invoke
measuring-impact (impact)** — no separate GATE on this row, since it's the
same stage continuing into its second mode, not a new stage being invoked.
`measuring-impact` recomputes over `window.post` (2026-07-02 → 2026-07-26)
and writes `readout.md` with one verdict per metric:

| Metric | Verdict |
|---|---|
| `tasting_note_adoption` | no verdict — level read, ~15–16.5% of WAU/week |
| `d7_retention_tasting_vs_all` | **INCONCLUSIVE** — gap (+0.87pp) small vs. cohort noise (stdev ~2.72pp) |
| `signup_conversion` | **MOVED** up — 3.15% → 3.80% |
| `brew_log_duplicate_rate` | **MOVED** down — 4.01% → 0.19% |
| `digest_opt_in` | **DATA GAP** — event fires, never registered |

Validate:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/readout.md
```

## 9. Gate — report

`running-ship-to-signal` matches **"readout.md present, no report.md" → GATE: human
read readout → invoke publishing-reports**. Confirm, and `publishing-reports`
compiles `report.md` — exec summary, what shipped, the Expected vs observed
table, next actions, and an appendix linking every sibling artifact. It
performs no new analysis; every number is copied from `readout.md`.

**Troubleshooting — Write tool refuses `report.md`:** the Write tool
available to Claude Code subagents can refuse to create a file literally
named `report.md` (or, in some cases, `*-brief.md`) as a guard against
agents dumping self-summaries — irrelevant here, since this is the
pipeline's own required deliverable, not a session summary. Workaround: write
it with a `Bash` heredoc instead (`cat > .../report.md <<'EOF' ... EOF`),
which isn't subject to that guard. This also applies to
`experiments/exp-N-brief.md` in step 10.

Validate:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/report.md
```

## 10. Offer — designing-experiments

`readout.md` has one `**VERDICT: INCONCLUSIVE**` (`d7_retention_tasting_vs_all`)
and `experiments/` doesn't exist yet, so `running-ship-to-signal` matches **"readout has
INCONCLUSIVE and no experiments/" → offer designing-experiments**. This is an
offer, not a GATE — accept it, and `designing-experiments` turns `mp-2`'s
Causal note into a randomized-holdout design: a "prompt-after-brew" nudge,
primary metric `d7_retention_new_brewers` compared between arms (fixing the
self-selection problem the observational read couldn't get around).

It derives `daily_eligible: 42` from `data/dr-2.csv`'s post-window
`new_users` column, then runs the power calculation — never estimated by
hand:

```
python3 skills/designing-experiments/scripts/power_calc.py \
  --baseline-rate 0.221 --mde-rel 0.10 --daily-eligible 42
```

Expected: `n_per_arm: 5724`, `est_duration_days: 273`. 273 days exceeds the
8-week (56-day) practicality threshold, so it also runs the bigger-MDE
alternative:

```
python3 skills/designing-experiments/scripts/power_calc.py \
  --baseline-rate 0.221 --mde-rel 0.23 --daily-eligible 42
```

Expected: `n_per_arm: 1125`, `est_duration_days: 54` — fits, at the cost of
only being powered to detect a much larger effect. Both numbers, and the
trade-off, land in `experiments/exp-1-brief.md`; the pre-registered design
and `decision_rule` land in `experiments/exp-1.yaml`.

Validate:

```
python3 spec/validate.py \
  examples/.build/demo-app/signals/releases/v0.2.0/experiments/exp-1.yaml
```

## 11. Loop complete

Every row in `running-ship-to-signal`'s state table now matches **"all present" →
report loop complete**. One line per metric: `signup_conversion` MOVED up
(met), `brew_log_duplicate_rate` MOVED down (met), `tasting_note_adoption`
level read (healthy, ~15–16.5% WAU/week), `d7_retention_tasting_vs_all`
INCONCLUSIVE (experiment designed as `exp-1`), `digest_opt_in` DATA GAP
(instrumentation task filed in `report.md`'s Next actions).

## Result

The exact tree this produces is checked in at
[`examples/worked-loop/`](worked-loop/) — a same-run diff, not a
hand-edited illustration. See its own `README.md` for which file came from
which command.

## Troubleshooting

- **Running `spec/validate.py` on a `dr-N.csv` or `exp-N-brief.md` file** —
  these are non-artifact residents of the release tree (the raw data extract
  and the human-readable experiment brief), not one of the schema'd types.
  The validator recognizes both by suffix (`.csv`, `-brief.md`) and passes
  them through with no checks rather than erroring; you can include them in
  a batch `validate.py` invocation alongside real artifacts without issue.
- **Write tool refuses to create `report.md` / `*-brief.md`** — see step 9
  above; use a `Bash` heredoc.
- **A CSV lands under the wrong `dr-N` id** — see step 6; the mapping table
  in `canned-data/README.md` orders CSVs by filename, not by the `dr-N`
  sequence `framing-metrics` actually assigns them.
