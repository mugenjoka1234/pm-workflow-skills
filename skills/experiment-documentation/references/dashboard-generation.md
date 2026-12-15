# Dashboard generation — Flow 3/4 detail

Referenced from `SKILL.md`'s Flow 3/4 checklist. Produces the supporting chart/trend dashboard for an experiment: a single self-contained static HTML file, `signals/experiments/<slug>-dashboard.html` in the resolved signals location, linked from the experiment doc.

**When:** Flow 3 (update with results) and Flow 4 (create in results-filled state) only — Flow 1/2 have no real data to chart. Re-running this step on a later Flow 3 pass (once a "revisit when X matures" gap resolves) is how a dashboard refreshes; there's no separate refresh flow.

**Availability — degrade gracefully, never block.** The dashboard is built from aggregate data the user supplies or authorizes you to fetch with their own tools. If that data genuinely isn't available this session, name it plainly as an open gap in the doc ("dashboard not yet generated — needs <specific data>") and finish the rest of the checklist. Never invent chart data, and never let the dashboard's absence block the doc itself.

## What the dashboard contains

1. **Glossary & methodology first.** The first section defines, for a reader with zero context: what the underlying change actually is (one plain sentence), every cohort/group and exactly what defines membership, every metric name used anywhere on the page, what `n` represents (a live count, or a cohort frozen at a point in time — say which), and the data source. Per-chart notes then stay short and point back to the glossary rather than re-defining terms — same "say each fact once" discipline as the doc.
2. **Charts that answer the doc's questions** — decision metric trajectory, cohort comparison, guardrails. Each chart carries a one-line insight ("Adopters: 2.1% pre-launch week → 30.9% post-launch week") and the query or method that produced it, shown alongside so the number is reproducible.
3. **A "last updated" stamp** with the date the data was pulled, and whether each metric is fixed-window or rolling (below).

Render charts with inline SVG or CSS bars generated from the aggregate numbers — the file must be self-contained: no external scripts, fonts, or CDN links, so it still opens years later from the repo alone.

## The anchor-date rule (the one that matters most)

A dashboard that looks live but can't move is worse than no dashboard. The failure mode: every window hardcoded as independent calendar literals, so a week later nothing has changed and nobody knows why.

- **Exactly one fixed calendar date per dashboard: the real inflection point** — ship date, allocation-start date, whatever milestone "pre" and "post" anchor to. Name it once (`SHIP_DATE`) in the spec/queries; never retype the literal.
- **Every other boundary is arithmetic on that anchor** (`SHIP_DATE - 3`, `SHIP_DATE + 30`) or on the current date for a genuinely rolling metric ("engagement, rolling 30 days").
- **Fixed-window metrics stay fixed on refresh — and that's correct.** "The 3 days right after launch" doesn't move; what changes is cohort size as more users adopt. Say so in the chart's insight text so a stable window isn't mistaken for a stale one.
- **Rolling metrics genuinely move** on every refresh. Use that shape when the question is "how are things right now," not "what happened at launch."
- **Never ship a decorative refresh button.** If refresh isn't wired to anything real, there is no button — the "last updated" stamp and the reproducible query are the honest interface. If a refresh path exists but is untested end-to-end, label it exactly that.

## Data discipline

- **Aggregate only.** Every query behind a chart aggregates (`GROUP BY` / `COUNT` / `AVG`); never a raw per-user `SELECT`. The dashboard file is committed to a repo and embeds both the query text and its results — per-row data must never land in it.
- **Every query stands alone.** Copy-pasteable into a SQL client and runnable as-is. If cohort logic is shared across charts, repeat the shared CTEs in each query rather than referencing a temp table that only exists in someone else's session.
- **Verify event names against source before querying.** Confirm the exact event string and which UI actions fire it — in the codebase's event definitions and, where the user provides access, a live count. Don't reuse an event name from a prior doc's prose without re-checking; the same event often fires from several call sites, which can make two populations impossible to split.
- **Sanity-check before charting.** Run each query (or check the supplied numbers) for sensible cohort sizes and rates first. If a metric can't be reconciled with the published doc, leave it out and name the gap — don't guess a number that makes the chart look complete.
- **No credentials in the artifact or the spec.** Connection details belong in the user's own environment/tooling, never written into the dashboard, its spec, or this skill's outputs.

## Chart-shape pitfalls

- **Grouped bars** (two cohorts × pre/post): use the wide/pivoted shape — one row per cohort, separate `pre` and `post` values drawn side by side. The long shape (one value column + a color/group dimension) overlaps bars at the same x position in several charting approaches, silently hiding the shorter bar. Visually verify every multi-series chart before trusting it; this failure looks complete and shows the wrong data.
- **Matched windows** for cohort deltas, per `state-discovery.md` — unequal pre/post lengths manufacture decline.
- **Label `n` on every comparison.** A rate without its denominator is not a finding.

## Spec file (optional but recommended)

When the dashboard will be refreshed more than once, keep a small spec next to it (`<slug>-dashboard-spec.yaml`) capturing: title, the anchor date, glossary entries, and per-chart {title, insight, query, result data, fixed-or-rolling}. Regenerating the HTML from the spec keeps refreshes mechanical and the queries reviewable. For a one-off dashboard, embedding the queries in the HTML itself is enough.

## Handoff mode

If you can't generate the file directly (no data access this session, user prefers their own dashboard tool), print exactly what would be built — glossary, chart list with queries, anchor date — as copy-pasteable blocks, and record the named gap in the doc. A handoff is a stated gap, never a silent skip. Likewise, publishing the dashboard anywhere beyond the signals location (a team hub, a wiki) is the user's explicit call — ask, don't auto-publish.
