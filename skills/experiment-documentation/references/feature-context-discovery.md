# Feature-context discovery — Step 0.1.5 detail

Referenced from `SKILL.md`'s Step 0. Runs once, right after 0.1 (existing doc state) and before 0.2/0.3/0.4 — because what it finds informs all three: a PRD may state the intended gating mechanism (0.2), the intended cohort/allocation (0.3), and the intended decision metric (0.4).

## Why this step exists

The classic failure: a first draft claims "no hypothesis was pre-registered" and "no experiment exists — observational only," when in fact a PRD with a full hypothesis and experiment design exists, and an experiment was registered in the platform. The sources were reachable the whole time; they just weren't searched *before* drafting. This step makes that search happen first.

**Best-effort means always attempt it, with real search discipline** — not *skip it when the first search comes up empty*. Never let "best-effort" become an excuse to search once, loosely, and move on. Equally, it never blocks: if a source genuinely isn't reachable from this session (no access, no connector, user doesn't know where it lives), name that as a specific gap and proceed.

## Sources to check, in order

Adapt to whatever the user actually has — a wiki, a docs folder in the repo, an issue tracker, an experiment platform. The shapes generalize even when the tools differ.

### 1. Walk the issue hierarchy to the initiative

If the change has an issue-tracker ticket, walk its parent chain upward — leaf → parent → that parent's parent — **checking linked issues at every level**, not just the first epic-typed ancestor. The link to the product-discovery/initiative ticket (the one carrying the PRD) doesn't reliably sit at a fixed hop count or issue type; it can be on the epic, a story one hop short, or an initiative one level past the epic. Stop as soon as a discovery/initiative link is found. Those tickets should carry their own linked design docs — check those direct links first; keyword search is the fallback, not the default.

This same parent walk serves `state-discovery.md`'s sibling-doc check (0.3). Run it once, use it for both.

**If no initiative link exists anywhere in the chain:** keyword-search the team's docs using multiple terms — the feature's name, the repo name, the ticket prefix — never just the leaf ticket number alone. Feature names surface PRDs; ticket numbers often don't.

**Multiple plausible candidates: don't guess, and don't silently pick one.** Read enough of each to check whether it names *this specific feature or ticket*, not just a broad shared theme. If more than one genuinely passes, name all of them in the doc as candidate sources. If none passes, that's a real "no PRD found" result — not a forced pick from whatever search surfaced.

### 2. Sweep roadmap / vision / strategy docs

Even when a direct PRD is found, also search the team's roadmap, vision, strategy, and high-level-design docs — a feature-specific PRD misses adjacent context these carry (dependencies, sibling initiatives, sequencing). Search by document *type* (title containing "Roadmap" / "Vision" / "Strategy" / "High Level Design") scoped to the team's space — never a hardcoded page list, which drifts.

### 3. Check any team knowledge base / wiki in the repo

If the team keeps a markdown knowledge base (in this repo, a sibling repo, or the signals repo), search it the way its own index documents: read its index for orientation, grep frontmatter/titles for the feature and journey, read the top few candidate pages, fan out one hop on related links if needed, cap at roughly 15 pages. Prefer a local checkout if the user has one; fall back to the hosting API.

**Treat sources as complementary; never let one silently overrule another.** When a knowledge-base page and a PRD disagree (a status field vs. a narrative claim), say so in the doc — which source claims what, and which looks more current — rather than picking one invisibly. A `confidence`/`status` field disagreeing with a doc's own claim is itself worth surfacing.

### 4. Check the experiment registry, independent of the above

If the team uses an experimentation platform, check its registry/metadata by feature-name pattern — never rely only on "did the user mention an experiment" or an existing doc's unverified "none" claim. If the platform isn't reachable from this session, ask the user, and record the answer as user-reported rather than verified.

**Keyword search can return many matches — filter before concluding.** Flag rollouts are often tracked in the same registry as real experiments: one-sided allocation, no control arm, sometimes with substantial traffic. Distinguish a real randomized experiment (traffic split across genuinely distinct named variants) from a flag artifact before applying the table below. If more than one real candidate remains, report all of them — a feature can legitimately have both a flag-gated rollout and a separate randomized test on a different population.

| Finding | Report as |
|---|---|
| A real experiment with actual traffic and a real start date | Use its cohort/metrics as ground truth |
| A registered experiment with zero sample and no start date | **"Registered, never launched"** — a distinct, meaningful state showing real prior intent; never collapse it into "no experiment" |
| No match after filtering out flag artifacts | "No experiment found" — now actually verified, not assumed |

## What to extract, and how to state it

When any source finds real prior design work, extract: the hypothesis, the decision metric plus guardrails and informative metrics (with exact event/metric names as given), and the intended cohort/experiment design. State this as what was **planned**, explicitly distinct from what's actually **shipped** and measurable today — the Executive Summary and Hypothesis sections need both when they diverge, not just one (see the planned-vs-shipped rule in `SKILL.md`).

## The reconciliation fork — when a planned metric isn't live

Once a planned decision metric is found, check whether its required events are actually live (Step 0.4 / `measurement-readiness.md`) — never assumed from the design doc's say-so.

- **If live:** use the metric exactly as designed. Don't substitute a weaker proxy because deriving one felt more available.
- **If not live:** before declaring it uncomputable, check for prior art — existing saved queries, published analyses, a generic page-view/screen event carrying the feature's route or name in a property. A narrower view-only event can undercount real engagement badly; if a more trustworthy alternate exists, use it and say plainly why. Also sanity-check the query itself before concluding "data not available": a slow or failing query is often a wrong filter/partition column, not missing data. Check the query, then conclude.
- **If genuinely nothing usable exists:** that's the specific gap to log — name the planned metric, that it was never instrumented, and that no verified alternate exists. Never quietly invent a proxy and present it as the intended measurement.
