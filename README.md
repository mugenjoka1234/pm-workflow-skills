# ship-to-signal

Close the gap between shipping and knowing what happened. ship-to-signal is a Claude Code skill set that turns product deployments into measurable outcomes through systematic metric collection, baseline establishment, and experiment design.

## Status

**POC** — Active development phase. Architecture and workflow validated end-to-end against a synthetic fixture (see [`examples/`](examples/)). Interfaces and artifact schemas subject to refinement.

## The loop

Five stage skills carry a release through the loop, one artifact at a time; a sixth — `running-ship-to-signal` — is the one you actually talk to. It never analyzes anything itself: it inspects a release directory's artifacts and invokes exactly the next stage, gating at every human checkpoint (see its state table in [`skills/running-SKILL.md`](skills/running-SKILL.md)).

1. **writing-release-notes** — Parse a git release range (commits + diffs) into `shipped-changes.json` (what shipped, by change) and `release-notes.md` (for the team and for stakeholders).
2. **framing-metrics** — Map each shipped change to a primary metric, guardrails, and a pre-registered expected direction — decided before any data is pulled — then draft the data requests that would test it.
3. **measuring-impact** — Compute a pre-change baseline, then a post-change impact readout with an honest MOVED / FLAT / INCONCLUSIVE / DATA GAP verdict per metric.
4. **publishing-reports** — Compile the readout into a single `report.md` — exec summary, what shipped, expected vs. observed, next actions — for a human to send onward. It performs no new analysis and never transmits the file itself.
5. **designing-experiments** — Turn an INCONCLUSIVE readout (or a risky pre-ship change) into a pre-registered, adequately powered randomized experiment: hypothesis, variants, power-calculated sample size, decision rule.
6. **running-ship-to-signal** — The orchestrator above stages 1–5. Ask it "what's the next signal step" or "run the ship-to-signal loop" and it reports where the release actually is (by file existence and `status:` fields, never by assumption) and invokes the next stage.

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

## Design principles

**Data fetch is external.** Skills emit requests for data; a human or external system fulfills them. No direct database or analytics API access — this keeps skills portable and auditable.

**Human gate at every handoff.** Each skill produces a proposal or report for human review before the next skill acts. Automation handles analysis; humans hold the keys.

**Artifacts are the API.** Skills communicate through YAML and JSON files on disk. No shared state, no message passing — just clear, versioned contracts that survive hand-offs and tool changes.

## Repo

Published at [github.com/mugenjoka1234/pm-workflow-skills](https://github.com/mugenjoka1234/pm-workflow-skills) (MIT). Every path in these docs is relative to this repo's root, and nothing here depends on anything outside it. Fork it to adapt the skills to your own stack; the eventual install path is an installable skill set (`npx skills add`, or equivalent) once the interfaces and schemas above stabilize past POC.

## Dependencies

No runtime dependencies for the skills themselves. `spec/validate.py` requires `pip install pyyaml`.

## Evals

`evals/` holds a headless, deterministically-graded eval suite: per-stage cases isolated by frozen upstream artifacts, plus a full-loop E2E, each driving a fresh `claude -p` agent against the SKILL.mds and grading the artifacts against the fixture's designed ground truth. `bash evals/run.sh` locally, or the manual `skill-evals` GitHub Action. See [evals/README.md](evals/README.md) — run it after any skill edit.

## License

MIT — see [LICENSE](LICENSE).
