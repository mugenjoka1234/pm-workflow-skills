# Design & provenance

Distilled history for whoever (including future-me) picks this project back up cold. Not a construction log — the task-by-task build plan that produced this repo isn't reproduced here; what's here is the reasoning that should survive any future rewrite.

## Origin

The premise: AI made shipping cheap, which didn't shrink the work — it moved the bottleneck to *knowing whether a change worked*. Every cheap ship creates a learning obligation (a metric worth checking), and that obligation piles up faster than a team can review it by hand. Change-intelligence tooling (release notes, changelogs) is commoditized; guarded data access and experimentation platforms are mature; but nothing in open source connects "here's what shipped" to "here's what you should measure" — that gap is what this project fills.

## Architecture decisions, and why

- **Artifact pipeline, not a single orchestrator skill.** Five stage skills (`writing-release-notes`, `framing-metrics`, `measuring-impact`, `publishing-reports`, `designing-experiments`) each read and write typed files; a thin sixth skill (`running-ship-to-signal`) inspects file/status state and invokes exactly one stage per pass. This makes every handoff a reviewable file, not a hidden intermediate — a human (or an eval) can inspect `metric-proposals.yaml` before any data gets touched, without needing to understand the skill that produced it.
- **Data access is external, on purpose.** No skill ever queries a warehouse. `metric-framing` emits `data-request.yaml` files (grain, columns, window, comparison — deliberately dumb, fulfillable by someone with no view of the code); whatever system or human fulfills them writes `data/<id>.csv` + `.meta.yaml` and flips `status: fulfilled`. This keeps the skill set stack-agnostic and auditable, and was a non-negotiable requirement from the start, not a caught issue — see `docs/data-access-guardrails.md` for the guardrail checklist a fulfiller should implement (not implemented by this repo; that boundary is deliberate).
- **Human gate at every stage.** Every skill's workflow ends with an explicit STOP. This is a design principle, not a formality — but see the honesty note below about what it actually caught in this project's own build.
- **Pre-registration discipline.** `expected_direction` in a metric proposal is set from reasoning about the change's intent, before any data is looked at, and is never revised after seeing numbers. A readout's `Pre-registered direction: ... — met/not met` line exists specifically so a verdict can't be quietly softened to agree with what was hoped for.
- **Verb-first skill names.** Originally named as nouns (`release-notes`, `metric-framing`, ...); renamed to gerunds (`writing-release-notes`, `framing-metrics`, ...) before first real use, following skill-authoring conventions (active voice, name by what the skill does) and because names are the invocation surface for any downstream automation — cheap to fix before anything depends on them, expensive after.

## The eval architecture

Deterministic grading, not an LLM judge, gates every eval case — a fixture ("brewlog," a synthetic app with staged git history) was built with canned data *engineered* to produce known-correct verdicts (two clear effects, one genuinely noisy/confounded comparison, one missing dataset), so grading is fact-checking against `evals/ground-truth.json`, not taste. A **cross-family qualitative judge** (the opposite model family from whichever executed the skill) reviews rationale depth, readout honesty, and stakeholder readability — informational only, never gating, because an LLM judge measures taste with taste.

Executor and judge are pluggable (`EVAL_RUNTIME=claude|gemini`) specifically so skill quality can be tested independent of any one model family. Finding, stated precisely because the sloppy version of it is more quotable and wrong: **skill capability transfers across model families — Gemini passed all five isolated stage cases on first try — but long-session judgment consistency is a per-model drift *rate*, not a property that cleanly separates one family from another.** A matched control (Claude re-run three times end-to-end, same fixture) diverged once in three; Gemini diverged three times in three, on the same underlying failure mode (skipping a second-order metric, mis-verdicting a no-baseline comparison in the long session despite handling the identical rule correctly in isolation). The eval buys you a *measurement* of that rate before you gate anything on a model choice — not a guarantee.

## The divergence ledger

Every real disagreement this project's own eval suite has surfaced, and who was actually at fault — kept here because "the eval flagged something" and "the skill was wrong" are not the same claim, and conflating them is how you end up overfitting a skill to your eval's own bugs.

| What happened | Ruling | What changed |
|---|---|---|
| Events counted by textual proximity to a diff hunk ("immediately around the call") instead of control-flow reachability | **Skill fault** | Rule rewritten as a control-flow question in `writing-release-notes` |
| A confounded, computed-but-noisy comparison rendered as a level read instead of a verdict | **Skill fault** (ambiguous spec boundary) | `spec/readouts.md` and `measuring-impact` bound the level-read-vs-INCONCLUSIVE boundary explicitly (see CLAUDE.md §2) |
| A contract line read as "one invocation writes both baseline and readout" | **Doc fault** | Reworded to state explicitly: one mode per invocation, two separate gates |
| A legitimate extra metric proposal broke an exact-match verdict-count assertion | **Eval fault** (over-strict grading) | Grader relaxed to subset-matching; extras logged as soft (non-gating) flags |
| Validator crashed on `data/*.csv` and `experiments/*-brief.md` — files that legitimately live in a release directory | **Eval-harness fault** | `spec/validate.py` dispatch extension-gated; those files pass through; regression test added |
| An agent burned turns calling a native skill-activation tool that can't see file-based skills (Gemini-specific) | **Harness/prompt fault** | Eval prompts now state explicitly that skills are plain files, read from disk |
| Second-order metric (a downstream effect, not just adoption) never proposed for a brand-new capability | **Split: skill under-specified, and a model judgment trait** | Nudge added to `framing-metrics`; divergence rate dropped but didn't reach zero for the non-authoring model family — documented as a rate, not eliminated |
| No-baseline metric verdicted MOVED in a long session, despite the identical rule being applied correctly in a short one | **Model trait** (long-session discipline decay, not family-specific — reproduced on both Claude and Gemini at different rates) | Nothing to fix in the skill; this is why the eval suite exists |

Net read: eval/harness bugs and skill bugs occurred about equally often; a third category — model traits and legitimate run-to-run variation the eval has to tolerate rather than "fix" — was just as large. An eval that can't absorb that third category will train you to overfit skills to the eval's own assumptions.

## Known-open, not yet fixed

See CLAUDE.md's "Known open issues" section — git rename-descriptor handling in `collect_changes.py`, and edge-case input guards in `power_calc.py`. Both are pre-existing gaps that surfaced from reading the code, not from a failing eval case; fix before the first real (non-fixture) repo run.

## Fuller narrative, if you have access to it

The original build — one session, subagent-driven development with per-task and whole-branch code review, then this eval program — was documented in more narrative form in a companion content-writing repo on the author's machine (design spec, task-by-task implementation plan, and two blog drafts: one about the pipeline itself, one a field report on delegating validation to agents that includes this same divergence ledger with commit-level citations). That repo isn't required for anything here and may not exist for other forks of this project — everything you need to iterate on this codebase is in this file, `CLAUDE.md`, and `evals/README.md`.
