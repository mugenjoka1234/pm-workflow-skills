# ship-to-signal

**For product managers and PM-adjacent builders who ship with AI agents and then can't answer "did it work?"**

Close the gap between shipping and knowing what happened. ship-to-signal is a set of eleven agent skills that turns product deployments into measurable outcomes through systematic metric collection, baseline establishment, and experiment design — plus the readiness and communication work around the loop: usability audits before you ship, experiment documentation, event-instrumentation validation, and launch announcements after.

## Install

In Claude Code:

```bash
claude plugin marketplace add mugenjoka1234/pm-workflow-skills
claude plugin install ship-to-signal@pm-workflow-skills
```

Then ask: "what's the next signal step?" — the orchestrator skill inspects your release and runs the next stage, stopping at every human checkpoint.

**Other agent tools:** each skill is a standard `SKILL.md` folder (name + description frontmatter, no Claude-specific fields), so the same folders should work in tools that read the Agent Skills format from `.agents/skills/` (Codex, Cursor, Copilot, Gemini CLI). Clone this repo and copy or symlink the contents of `skills/` into your tool's skills folder, keeping the folders side by side so their relative references resolve. This path is untested so far — if you try it, an issue saying what worked (or didn't) is very welcome.

## What the output looks like

A readout gives one honest verdict per metric — including "we can't tell yet" and "the data was never registered." This excerpt is from the synthetic `brewlog` fixture in [`examples/WALKTHROUGH.md`](examples/WALKTHROUGH.md) (made-up product, made-up numbers, real pipeline):

| Metric | Verdict |
|---|---|
| `signup_conversion` | **MOVED** up — 3.15% → 3.80% |
| `brew_log_duplicate_rate` | **MOVED** down — 4.01% → 0.19% |
| `d7_retention_tasting_vs_all` | **INCONCLUSIVE** — gap (+0.87pp) small vs. cohort noise (stdev ~2.72pp) |
| `digest_opt_in` | **DATA GAP** — event fires, never registered |

The full walkthrough runs the whole loop end to end in about 15 minutes, with every command and expected output.

## Status

**Early, and in active use.** The core loop is validated end-to-end against a synthetic fixture (see [`examples/`](examples/)) and graded by the eval suite in [`evals/`](evals/). The newer skills (usability-audit, experiment-documentation, announcing-release, validating-event-instrumentation, eval) come from a longer iteration elsewhere, scrubbed and generalized; they have not yet had the same fixture/eval treatment, so treat their output with the same skepticism the skills themselves apply to metrics. Interfaces and artifact schemas may still move — feedback and issues are welcome and genuinely shape what gets fixed first.

## The loop

Five stage skills carry a release through the loop, one artifact at a time; a sixth — `running-ship-to-signal` — is the one you actually talk to. It never analyzes anything itself: it inspects a release directory's artifacts and invokes exactly the next stage, gating at every human checkpoint (see its state table in [`skills/running-ship-to-signal/SKILL.md`](skills/running-ship-to-signal/SKILL.md)).

1. **writing-release-notes** — Parse a git release range (commits + diffs) into `shipped-changes.json` (what shipped, by change) and `release-notes.md` (for the team and for stakeholders).
2. **framing-metrics** — Map each shipped change to a primary metric, guardrails, and a pre-registered expected direction — decided before any data is pulled — then draft the data requests that would test it.
3. **measuring-impact** — Compute a pre-change baseline, then a post-change impact readout with an honest MOVED / FLAT / INCONCLUSIVE / DATA GAP verdict per metric.
4. **publishing-reports** — Compile the readout into a single `report.md` — exec summary, what shipped, expected vs. observed, next actions — for a human to send onward. It performs no new analysis and never transmits the file itself.
5. **designing-experiments** — Turn an INCONCLUSIVE readout (or a risky pre-ship change) into a pre-registered, adequately powered randomized experiment: hypothesis, variants, power-calculated sample size, decision rule.
6. **running-ship-to-signal** — The orchestrator above stages 1–5. Ask it "what's the next signal step" or "run the ship-to-signal loop" and it reports where the release actually is (by file existence and `status:` fields, never by assumption) and invokes the next stage.

## Around the loop

Five more skills sit alongside the core loop:

- **usability-audit** — Pre-ship readiness: synthetic-persona usability audits of a page or prototype (14 SMB personas, SUS / PURE / Nielsen scoring, four modes from inline review to recorded-session replay). Findings land in `signals/ux-reports/` and can feed `framing-metrics` as readiness input. Browser-driven modes need a browser tool (e.g. Playwright MCP); replay mode optionally uses a session-recorder plugin if you have one — both degrade gracefully when absent. `skills/report-assets/` renders audit reports to HTML.
- **validating-event-instrumentation** — Confirm analytics events actually fire — static code check, plus a live warehouse check if you have a warehouse query tool connected — before trusting a tracking-plan claim.
- **experiment-documentation** — A complete experiment document (hypothesis, design, metrics, guardrails, readiness), stakeholder HTML summary, and dashboard, with state discovery so refreshes update the existing doc instead of duplicating it. Generic by design: it writes files to your signals location and does not publish to any wiki, experimentation platform, or slide deck — bring your own for those.
- **announcing-release** — The narrative counterpart to `publishing-reports`: a stakeholder launch announcement (chat-ready) with impact framing, credits, and an optional demo GIF/video. It drafts; a human posts.
- **eval** — Evaluates usability-audit reports against a fixture of known findings (signal rate, version scores), so audit quality is measured, not vibes. Fixtures are bring-your-own.

Supporting pieces: `skills/knowledge/` (experimentation notes — power, guardrails, common pitfalls — that the loop skills link to) and `skills/signals-storage.md` (where artifacts land; see below).

## Artifacts

The skill set produces and consumes six artifact types across seven files (`baseline.md` and `readout.md` share one spec, [`spec/readouts.md`](spec/readouts.md), but are two files). See [`spec/`](spec/) for schemas. `report.md` ([`spec/report.md`](spec/report.md)) is a seventh, separate thing — the pipeline's compiled, human-facing output, not one of the six that a later skill reads back in.

- `tracking-plan.yaml` — Instrumentation spec (metrics, events, dimensions).
- `shipped-changes.json` — What was deployed and when.
- `metric-proposals.yaml` — Proposed metrics and their definitions.
- `data-request.yaml` — Requests to analytics for historical baselines or live feeds.
- `baseline.md` / `readout.md` — Human-readable baseline reports and measurement results.
- `experiment-proposal.yaml` — Experiment design: hypothesis, success criteria, sample size, duration.

```
tracking-plan.yaml
       |
       v
 [writing-release-notes]  ---------------->  shipped-changes.json
       |
       v
 [framing-metrics] --------------->  metric-proposals.yaml + data-request.yaml
       |                                        |
       |                                        v  (fulfilled externally, per
       |                                data/<id>.csv + <id>.meta.yaml   spec/data-request.md)
       v
 [measuring-impact] -------------->  baseline.md  -->  readout.md
       |
       v
 [publishing-reports] ------------->  report.md  (human sends it — the skill doesn't)
       |
       v   (only if a readout verdict is INCONCLUSIVE)
 [designing-experiments] ---------->  experiment-proposal.yaml

 running-ship-to-signal sits above every box: it inspects signals/releases/<id>/ for
 these artifacts and invokes exactly the next one.
```

## Quickstart

The first three commands of the full walkthrough — enough to build the fixture, see `writing-release-notes`' collection script turn a git range into change JSON, and confirm `spec/validate.py` runs clean against a real artifact:

```
bash examples/build_fixture.sh

python3 skills/writing-release-notes/scripts/collect_changes.py \
  --repo examples/.build/demo-app \
  --from-ref v0.1.0 --to-ref v0.2.0

python3 spec/validate.py \
  examples/.build/demo-app/signals/tracking-plan.yaml
```

(The third command validates the fixture's `tracking-plan.yaml`, which ships as part of the fixture itself and exists right after step 1 — command 2 above only prints `collect_changes.py`'s JSON to stdout; turning that into `shipped-changes.json` on disk is `writing-release-notes`'s job, the next step in the full walkthrough below.)

See [`examples/WALKTHROUGH.md`](examples/WALKTHROUGH.md) for the rest of the loop (~15 minutes, every command and expected output included), and [`examples/worked-loop/`](examples/worked-loop/) for the exact tree that run produces.

## Using on your own repo

1. **Seed a tracking plan**, if your repo doesn't have `signals/tracking-plan.yaml` yet:
   ```
   python3 skills/framing-metrics/scripts/seed_tracking_plan.py --repo <your-repo> \
     > <your-repo>/signals/tracking-plan.yaml
   ```
   Scans your source for `track(...)`-shaped calls and drafts a starter plan — every event lands `status: proposed`, a guess. Review and edit before treating it as ground truth. (`framing-metrics` also does this automatically, and stops for review, if the file is still missing when it runs.)
2. **Run `writing-release-notes` on your last release** — the range between your last two tags:
   ```
   python3 skills/writing-release-notes/scripts/collect_changes.py \
     --repo <your-repo> --from-ref <prev-tag> --to-ref <latest-tag>
   ```
   Then ask Claude Code to run the `writing-release-notes` skill against your repo (or say "write release notes for `<prev-tag>..<latest-tag>`") to turn that JSON into `signals/releases/<release-id>/shipped-changes.json` and `release-notes.md`.
3. **Go.** Ask "what's the next signal step" — `running-ship-to-signal` takes it from there.

## Where artifacts are stored

The first time a skill needs to save something, it asks where ship-to-signal artifacts should live — nothing is created before you answer:

1. **A separate signals repo** (recommended if you work across multiple repos): one repo under your own account holding signals from every project. Setup lets you choose the owner (default: your GitHub account), the name (suggested: `ship-to-signal-data`), and visibility (private recommended) — or point at a repo you already have. Writes are atomic commits via the GitHub API using your existing `gh` login; no local clone needed.
2. **Inside each project repo**: a `signals/` folder alongside the code.

Your answer is saved to `~/.claude/ship-to-signal/config.json`. To override it for one project, that project gets `.claude/ship-to-signal/config.json` instead — just tell the skill ("for this project, keep signals in the repo") and it writes the config for you. Every skill reports exactly where its output landed: a local path, or the commit URL in your signals repo. One exception either way: `signals/tracking-plan.yaml` stays in the code repo, next to the instrumentation it registers. Full contract: [`skills/signals-storage.md`](skills/signals-storage.md).

## Design principles

**Data fetch is external.** Skills emit requests for data; a human or external system fulfills them. No direct database or analytics API access — this keeps skills portable and auditable.

**Human gate at every handoff.** Each skill produces a proposal or report for human review before the next skill acts. Automation handles analysis; humans hold the keys.

**Artifacts are the API.** Skills communicate through YAML and JSON files on disk. No shared state, no message passing — just clear, versioned contracts that survive hand-offs and tool changes.

## Repo

Published at [github.com/mugenjoka1234/pm-workflow-skills](https://github.com/mugenjoka1234/pm-workflow-skills) (MIT). Every path in these docs is relative to this repo's root, and nothing here depends on anything outside it. Fork it to adapt the skills to your own stack. A Claude Code plugin manifest ships in [`.claude-plugin/`](.claude-plugin/) (`plugin.json` + `marketplace.json`), so the repo can be added as a plugin marketplace; interfaces and schemas are early-stage and may move.

## Dependencies

No runtime dependencies for the core skills. `spec/validate.py` requires `pip install pyyaml`. Optional, per skill: `gh` (authenticated) for separate-signals-repo storage and announcement credits; a browser tool such as Playwright MCP for usability-audit's driven modes; a session-recorder plugin for audit replay / announcement video; a warehouse query tool for live instrumentation validation. Each is skipped gracefully when absent, and the skill says so rather than implying a check happened.

## Evals

`evals/` holds a headless, deterministically-graded eval suite: per-stage cases isolated by frozen upstream artifacts, plus a full-loop E2E, each driving a fresh `claude -p` agent against the SKILL.mds and grading the artifacts against the fixture's designed ground truth. `bash evals/run.sh` locally, or the manual `skill-evals` GitHub Action. See [evals/README.md](evals/README.md) — run it after any skill edit.

## Feedback

Tried it and something broke, confused you, or surprised you? [Open an issue](https://github.com/mugenjoka1234/pm-workflow-skills/issues) — a sentence about what you ran and what happened is enough.

## License

MIT — see [LICENSE](LICENSE).
