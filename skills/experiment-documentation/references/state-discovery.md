# State discovery — Step 0.1–0.3 detail

Referenced from `SKILL.md`'s Step 0. The router states the three questions and the routing table; this file is how you actually answer them.

## 0.1 — Find (or confirm the absence of) an existing doc

If the user gave a path, use it. Otherwise resolve the signals location first (`../../signals-storage.md`), then check, in order:

1. `signals/experiments/<slug>.md` / `<slug>.html` in the resolved location, matching the experiment/feature name or slug.
2. The project repo's own `docs/` tree (and any experiments folder it already uses) for a matching name — real docs show up in more than one place, so check before concluding nothing exists.
3. `signals/releases/*/experiments/` in the resolved location — a `designing-experiments` proposal (`exp-N.yaml` + brief) may already exist for this experiment. That's an input to this skill, not a doc this skill edits in place.

In separate-repo mode, "check" means listing/reading that repo (e.g. `gh api repos/<owner>/<name>/contents/signals/experiments`, or a local clone if the user has one) — don't conclude "no doc" from the local filesystem alone when artifacts live elsewhere.

If truly nothing is found, this is a **new** doc.

If something is found, read it and determine:

- **Is it this skill's own format?** The HTML carries `data-experiment-doc` on the root element and the template's section classes (`header-box`, `test-design-box`, `control-box`/`treatment-box`). **Only this format is edited in place.** If the existing doc is a different structured format (an experiment proposal, a bespoke markdown writeup), say so plainly and ask whether to convert it, create this skill's doc alongside it, or stop — never silently overwrite or reformat a doc this skill didn't create.
- **Draft or resolved?** Read the header: neutral styling with a placeholder title ("W/L/I for [topic] - roll out/back") means **draft, no results yet**. Win/loss/inconclusive styling with a real title ("Win for … - Roll Out") means **results already filled in**. The markdown doc should agree; if the two disagree, that's a finding to surface, not paper over — the markdown is the source of truth.

## 0.2 — Where can the underlying change be validated? (never a blocking gate)

A branch/PR deployed to a dev or test environment is already enough to validate instrumentation — do not wait for a production merge to check whether something works.

**Determine the gating mechanism from the code itself — usually answerable with high confidence.** Read the actual conditional around the new code path, not just a name someone mentioned, and classify it:

| Mechanism | How to spot it in code | Where its live state comes from |
|---|---|---|
| **Feature flag** | A flag-check call (e.g. `useFeatureFlag('someFlag')`, a boolean config lookup) | The flag system's own config or the flag owner — code confirms the mechanism, not its current configuration |
| **Randomized experiment** | A bucket/cohort-assignment check, or an experiment ID referenced directly | The experimentation platform (or its exported metadata, if the user provides it) — dates, sample size, status |
| **Custom/hardcoded conditional** | A literal account/user-ID list, a plan-tier or employee check, any bespoke rule | Usually the code itself — membership criteria are often fully readable |
| **Ungated** | No conditional around the new path at all | Nothing further — full, unconditional release |

Don't conflate "I don't know the exact configuration" with "I don't know how this is gated." The mechanism is a code question; only a flag's runtime configuration (percentage vs. allowlist, and which) routinely needs an external source or a human.

**A flag's configuration cannot be inferred from behavior.** A real percentage rollout typically buckets an identity deterministically, so a returning user looks identical whether they're a rollout participant, a named tester, or an ordinary repeat customer. Check whether the flag system's configuration is directly queryable (a config/audit log, an exported snapshot) before inferring anything; if no such source is available, state that residual as a specific gap rather than guessing from click data. Note also that a flag's state changing (off → on or vice versa) is itself evidence of a deliberate decision to start or stop a ramp — worth recording with its date if known.

Also check for a plain branch/PR in a dev/test environment. Record *which* environment any validation claim came from — a dev-only confirmation and a production confirmation are not interchangeable, and the doc must never imply one when only the other was checked.

## 0.3 — Is there a real cohort to baseline against? (this one gates downstream work)

Unlike 0.2, this needs a specific milestone **and a date** — the merge/ship date (plain rollout) or the experiment's allocation-start date (gated rollout), whichever mechanism actually shipped the change. Source it from a `signals/releases/*/shipped-changes.json` entry for this change if one exists, from experiment-platform metadata the user provides, or from git history. If none exists, that is a real, articulable gap — state it exactly that way (see the gap-articulation rule in `SKILL.md`) rather than guessing a date.

**Before concluding "no baseline exists," step back from the literal ticket to the job or journey it serves.** A shipped change is rarely the whole story — it's one step inside a broader job-to-be-done (a filter redesign serves "find the data I need"; that serves "get value from reporting"). The metric that matters is usually at that broader level, not whether the new UI element itself got clicked. Work out, in order:

1. **What's the real outcome metric for this job — and does one already exist?** Check for a prior experiment, metric proposal, or team-stated guardrail/engagement metric covering the *same journey* (not necessarily this exact ticket) before inventing one. If none exists, reason it out: what is someone doing this job trying to accomplish, and what would show whether the change helped with *that* — not merely whether the new control got used.
2. **What analytical construct fits how this shipped?** Don't default to a population-wide pre/post just because a new event exists.
   - **True randomized split** — clean between-arm comparison; use it when it exists.
   - **Full unconditional flip** (everyone's experience changed on one known date) — population-level pre/post on the outcome metric is valid; there's no ambiguity about who was exposed when.
   - **Partial/optional rollout, or user-chosen usage** — neither above applies cleanly. Usually **adopter vs. non-adopter**: among the exposed population, compare those who engaged with the new experience against those who didn't, on the downstream outcome. A population pre/post on the new feature's raw click count conflates "did the outcome move" with "did enough people encounter the new thing yet."

A pre-existing event for the literal thing being replaced is still useful supporting context — a sanity check on raw volume, not the primary construct.

**Before trusting the non-adopter side, check it's actually one population.** "Everyone who isn't an adopter" often splits into "used the old mechanism" vs. "never did this job at all," with very different baselines — pooling them produces a comparison group that matches neither. Query explicitly: does a comparable "used the old thing" event exist, and how many of the comparison population fired it? Report the split before reporting a single non-adopter number. (This is the same comparison-group homogeneity check `framing-metrics` applies; if that skill already ran for this change, reuse its finding.)

**Matched-window deltas for a recently-formed cohort.** A reach-type metric (share with ≥1 event) is mechanically higher over a longer window regardless of any real effect, so diffing a long baseline window (30 days) against a short post window (a few days) shows decline for every recently-formed cohort — not a signal. Use equal-length windows immediately before and after the adoption moment for the delta; keep the longer window only for a separate "what's typical" level read, never for the delta itself.

**Check for sibling docs under the same initiative before re-deriving shared framing.** If the change belongs to a multi-feature initiative (see the parent-chain walk in `feature-context-discovery.md` — same lookup, run once, used for both purposes), check whether siblings already have experiment docs. If two or more do, or a doc exists for the initiative itself, the shared job-to-be-done and shared target metric belong in one shared reference doc that individual docs link to — not reinvented narrowly per feature. If exactly one sibling exists and this is the second, that's the signal to create the shared doc now. What stays in the individual doc: the feature-specific mechanism — why *this* control should reduce friction — since that genuinely differs per feature.
