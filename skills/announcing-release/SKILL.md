---
name: announcing-release
description: Draft a stakeholder-facing launch announcement (Slack-ready) for a shipped or about-to-ship release — a narrative post with business-impact framing, credits, and an optional demo asset it can generate itself (a stitched GIF or before/after screenshots from an existing usability-audit run, or a real Playwright-recorded video via session-recorder, an optional external plugin), distinct from writing-release-notes' short two-line stakeholder paragraph. Use when the user wants to announce a feature, write a launch post, draft a "what's new" Slack message, asks for a pre-release notification or "just launched" post, or wants a demo GIF/video/screenshot to go with one. This is the narrative, hype-toned announcement built from what shipped — for the analytical, verdict-driven performance report built from measured readout data instead ("how did the numbers turn out"), that's publishing-reports, not this skill.
---

# announcing-release

**Reads:** `shipped-changes.json` (always) + `metric-proposals.yaml` (launch mode only) + an optional `announcement-brief.yaml` → **Writes:** `announcement-pre-release.md` or `announcement-launch.md`, plus `announcement-brief.yaml` and an optional demo asset → **Gate:** no pipeline gate — nothing downstream in the ship-to-signal loop waits on this skill's output. That is narrower than "no human involvement": the workflow itself stops for human confirmation repeatedly on the way there (narrative fields, credits, demo asset choice, metric classification in launch mode) — see the Inputs, Demo asset, and per-mode workflow sections.

## Purpose

`writing-release-notes`' "For stakeholders" section is a short two-liner — useful as a log, not as something you'd post to a broader Slack channel. This skill produces the other kind of artifact: a narrative announcement with a hype-appropriate intro, a capability-grouped breakdown, business-impact framing, credits to the people who built it, and (optionally) a demo. It does not replace `writing-release-notes`' stakeholder paragraph — both exist side by side.

Two modes, keyed to where the release actually is in the ship-to-signal pipeline:

- **Pre-release mode** — run any time after `writing-release-notes` has produced `shipped-changes.json`, before shipping. No real metrics exist yet at this point (`framing-metrics` hasn't run), so the metrics mention is a forward-looking teaser, not a citation.
- **Launch mode** — run once `framing-metrics` has produced `metric-proposals.yaml` and the feature is actually live. The metrics section cites real Primary/Secondary metrics instead of teasing them.

If the user doesn't say which mode, ask: "Pre-release (hasn't shipped yet) or launch (already live)?"

## Inputs

- **Release dir** — `signals/releases/<release-id>/` under the root resolved per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md`: artifacts live repo-local under `signals/` in the target repo, or in your separate signals repo under your own account if you've configured one. State the resolved destination explicitly before reading or writing — call that root `<resolved-root>`. Same resolution `running-ship-to-signal` uses: if the user names a release-id, use it; if exactly one directory exists under `<resolved-root>/signals/releases/`, use it; if more than one exists, ask.
- **`shipped-changes.json`** (required) — read from the release dir. If it doesn't exist, stop and tell the user to run `writing-release-notes` first.
- **`metric-proposals.yaml`** (launch mode only) — read from the release dir. If launch mode is requested and this file doesn't exist, stop and tell the user to run `framing-metrics` first.
- **`announcement-brief.yaml`** (optional — may not exist on the first run) — read from the release dir if present, per `${CLAUDE_PLUGIN_ROOT}/spec/announcement-brief.md`; every field is optional. This file persists across both modes — write back any field the human confirms or provides during this run, so a later run (the other mode) doesn't re-ask what's already settled.

### Seeding narrative fields — sense-check, never blind trust

For every brief field **except `demo_link`** — which the Demo asset section below resolves on its own, narrower terms: an existing `demo_link` is used as-is, with no reconfirmation, because a human-provided recording link is unlikely to have gone stale the way a narrative paragraph can, and re-asking about it every run would be pure friction — resolve in this order, and always present the result as a suggested default the human can accept or edit — never silently commit a value without asking, whether it came from the brief file or was just derived:

1. **Already in `announcement-brief.yaml`?** Use it as the suggested default.
2. **Not in the brief, but derivable from evidence already collected?** Derive a candidate, per field:
   - **`credits`**: build a candidate list from every source below that's actually available — never invent a name, and let the human select/deselect from what's found rather than typing a list from scratch:
     1. **Commit authors**: run `git -C <target-repo> log -1 --format='%an%n%b' <sha>` for each commit sha listed across all of `shipped-changes.json`'s `changes[].commits`, collect the `%an` author line, and also scan the `%b` body text for `Co-authored-by: Name <email>` trailers — a bare author-only lookup silently drops squash-merge co-authors. The `-1` bounds the log to just that one commit; without it, `git log` walks and prints every ancestor too.
     2. **PR reviewers and commenters**: `release-notes.md` has no PR/branch header today — don't assume one exists. Derive it directly instead: get `owner/repo` from `git -C <target-repo> remote get-url origin`, then, for one of `shipped-changes.json`'s cited commit shas, run `gh api repos/{owner}/{repo}/commits/{sha}/pulls` to find the merged PR (GitHub's own commit→PR lookup). If `gh` isn't installed, isn't authenticated, or the lookup finds no PR, skip this source silently — the same graceful-degradation posture this file already uses for `session-recorder` in the Demo asset section. If a PR is found, run `gh pr view <number> --repo {owner}/{repo} --json reviews,comments` and add every reviewer/commenter name found — the people who caught issues or weighed in are part of "who helped ship this," not just the commit author.
     3. **A linked issue-tracker ticket, if the source branch names one**: prefer the branch name from source #2's PR lookup (`head.ref` on the PR object `gh api .../pulls` returned), if a PR was found there — a merged PR's source branch is often already deleted by the time this runs, so a fresh git lookup would find nothing for it, but the PR object still names it. Only fall back to `git -C <target-repo> log --format=%D -1 <shipped-changes.json's window.to_ref>` (decorated ref names still pointing at that commit) when source #2 found no PR at all. Either way, if a ticket-shaped token (`[A-Z]{2,}-\d+`) appears in the branch name found, look the ticket up with whatever issue-tracker tool is available in this session (if any) and add its assignee/reporter/watchers, if it has any. If no such tool is connected, skip this source silently. If no branch name is found by either path, or none contains a ticket-shaped token, skip this source silently.
     4. Dedupe by name across all three sources.
     - **If none of the three sources found anyone** (no commits with resolvable authors, no PR, no ticket), don't leave `credits` silently empty — tell the human plainly that no candidates were found and ask them to name the wider team directly, framed as a quick pick rather than free text (e.g. "@person-a, @person-b, or someone else — who should be credited?").
     - Present whatever candidate list resulted as an easy multi-choice confirmation, not an open-ended question — list the names found and ask the human to confirm, remove, or add, rather than asking them to retype the whole list. Ask for `@handle` mappings only if the human wants to supply them, otherwise use plain names.
   - **`why_it_matters`**: scan `shipped-changes.json`'s `changes[].summary` fields for one that already states a concrete, verifiable before/after behavior change (not every change will have one). If found, draft a one-or-two-sentence seed from it, in plain business language, citing which change/commit it's grounded in so the human can verify. If no change's summary supports a concrete claim like this, ask cold with no suggested default — don't invent business impact from a bare `feature`/`fix` type label.
3. **Neither in the brief nor derivable?** Ask fresh, no assumed default: `title`, `demo_link` (see Demo asset below before asking this one), `rollout.starts`/`rollout.ramp`, `plan_gating`, `stakeholders`.

**Weave confirmed values into the narrative — don't transplant them verbatim.** A human's answer to a clarifying question is often more detailed, more hedged, or more literal than the surrounding narrative's pacing — pasting it in exactly as given can make that one section read disproportionately long, cautious, or technical next to the rest of the announcement, breaking its overall flow. Once a field is confirmed, rewrite it to match the surrounding tone (upbeat, concise, framed toward the positive outcome) and the level of detail the rest of the announcement uses — keep the substance, not the exact phrasing. This applies to every narrative field sourced from a human answer, not just `why_it_matters`.

After the human answers, write every confirmed/edited value back to `announcement-brief.yaml` (creating it with `spec_version: 1` and `release_id` if it didn't exist).

## Demo asset

Resolve in this order. Never block writing the announcement on having a demo — if nothing applies, proceed without one.

1. **`announcement-brief.yaml` already has `demo_link`** — use it as-is; a human-provided pre-existing recording (Loom, etc.) always wins.
2. **Check both of the following and offer whichever apply — present both together if both apply, never silently pick one:**

   **GIF from a matching `usability-audit` run:**
   - Search `<resolved-root>/signals/ux-reports/usability-audit-*/readiness-findings.yaml` (the same resolved root as the release dir) for a run whose `target.page_title`/`target.url` plausibly matches this release (judgment call against `shipped-changes.json`'s `surfaces` — there's no scoring function, just "does this describe the same feature/flow").
   - Restrict candidates to Mode A/B runs only — check each candidate's `context.md` for its execution mode. Mode C produced no screenshots. Mode D's screenshots keep their original session-recorder filenames with no row-to-screenshot renumbering, so they aren't safely stitchable in capture order here — if the only match is Mode D, skip this path and use the session-recorder path below instead (a Mode D run already ran against an actual session-recorder session — a `/playwright-generator`-ready input directly).
   - If the matched run covers more than one persona (check its `context.md`), ask which persona's `screenshots/step-{persona-id}-NN.png` sequence to use — don't guess.
   - If found (single-persona, Mode A/B): list that persona's `screenshots/step-{persona-id}-*.png` files sorted by name (the `-NN` suffix is already capture order) and run:
     ```bash
     python3 <skill-dir>/scripts/stitch_gif.py \
       <screenshot-1> <screenshot-2> ... \
       --out <resolved-root>/signals/releases/<release-id>/demo.gif --frame-ms 1200
     ```
   - If **two** matching runs straddle the release window (one `generated_at` before `shipped-changes.json`'s `window.start`, one after), offer copying each run's last screenshot as a before/after pair instead of, or alongside, the GIF:
     ```bash
     cp <before-run-last-screenshot> <resolved-root>/signals/releases/<release-id>/demo-before.png
     cp <after-run-last-screenshot> <resolved-root>/signals/releases/<release-id>/demo-after.png
     ```
   - If no matching run exists: offer a fresh screenshot walkthrough of the feature's primary flow using the same browser tooling `usability-audit` already uses, then stitch those the same way. Fallback for this path, not the default.

   **Real video via `session-recorder`'s `/playwright-generator` (optional external plugin):**
   - `session-recorder` is an optional external plugin, not part of this repo. Check whether it is installed. If not, skip this path silently and gracefully — same posture as this repo's other optional dependencies. Never error, and never block the announcement on it.
   - If installed, list candidate sessions the way Mode D does: `find "$HOME/Library/Application Support/session-recorder/sessions" -name "meta.json" -exec stat -f "%m %N" {} \; 2>/dev/null | sort -rn | head -5`. This is a pure recency list, not a feature match — present the candidates (slug, profile, intent, date, from each `meta.json`) and ask the human to confirm which one, if any, is for this feature. Never auto-select.
   - If a Mode D usability-audit run was matched above, prefer whatever session it replayed over this raw recency list, if determinable from that run's `context.md`.
   - Once a session is confirmed, invoke the installed `/playwright-generator` command against it. Follow its own phases as written (input extraction, entity/test-data classification, human confirmation before it writes anything) — do not skip its confirmation step.
   - Once it writes the `.spec.ts`, tell the human: add `video: { mode: 'on' }` to that project's `playwright.config.js` `use` block, then run `npx playwright test <path> --headed`. Ask whether to run this now (a live run against a real target — valid auth state and stable locators required) or whether they'd rather run it themselves.
   - If a video is produced, copy or symlink it into `<resolved-root>/signals/releases/<release-id>/demo.mp4` (or whatever extension Playwright emits) — don't leave it only in `session-recorder`'s own session folder.
   - If this path fails for any reason (auth expired, locator drift, human declines), fall back to the GIF path above, or to no demo — never block the announcement.
3. **Neither path applies** — leave the demo field blank, as today.

Whichever demo asset exists (`demo.gif`, `demo-before.png`/`demo-after.png`, or `demo.mp4`), the announcement markdown's demo line must say explicitly to attach that file when posting (e.g. "📎 Attach `demo.gif` from this folder when posting") — Slack doesn't render a local file path pasted as text.

## Pre-release mode workflow

1. **Group `shipped-changes.json`'s `changes[]` by user-facing capability, not by commit or `chg-N` id.** One `changes[]` entry might be one capability; several might combine into one. Use each `summary` to write one bullet per capability under "What's Included" — lead with the capability name in bold, then one or two sentences of what it does for the user. Do not restate `surfaces`/file paths/commit shas here — that's `release-notes.md`'s job, not this one.

2. **Pull in the seeded/confirmed brief fields** from the Inputs section above: `title`, `why_it_matters`, `rollout`, `plan_gating`, `credits`, `stakeholders`, and the resolved demo asset (Demo asset section above).

3. **Write `announcement-pre-release.md`** into `<resolved-root>/signals/releases/<release-id>/`, in this shape — mandatory format, matching the density and tone of a real team Slack post, not a formal doc:

   ```markdown
   [Pre-release notification] - {title} - Expected Release Date: {rollout.starts}

   Hey everyone, {one-to-two-sentence hype intro using why_it_matters}!

   What's New: {title}
   {one-sentence value prop}

   What's Included
   - **{Capability 1 name}**
     {one or two sentences}
   - **{Capability 2 name}**
     {one or two sentences}
   [... one bullet per capability from step 1 ...]

   {If plan_gating is non-empty: "{feature name} requires one of the following plans: {requires, joined with ', '}." — one sentence per plan_gating entry.}

   {If a demo asset was resolved: "📎 Attach {demo filename} from this folder when posting." Otherwise omit this line entirely.}

   {If rollout is present: "We will release starting {rollout.starts}{if rollout.ramp: " and ramp up {rollout.ramp}"} to make sure everything works as expected. Also, look out" Otherwise: "Look out"} for the experiment post coming soon with the metrics we're looking to track here.

   I want to give a big thanks to the team, especially {credits, @-mention style} for all of their work here!

   {If stakeholders is present: "FYI {stakeholders, @-mention style}" Otherwise omit.}
   ```

   Fields with no value (e.g. no `plan_gating`, no `rollout`, no `stakeholders`) drop their entire line/paragraph rather than rendering an empty placeholder — never print "requires: []", "starting {rollout.starts}" with nothing filled in, or similar. The "look out for the experiment post" line is always present in pre-release mode — by definition, `framing-metrics` hasn't run yet at this point, so this is always a teaser, never a citation.

4. **Update `announcement-brief.yaml`** with any newly-confirmed field values from this run.

5. **Tell the user the saved path explicitly** — the full resolved destination (`<resolved-root>/signals/releases/<release-id>/announcement-pre-release.md`, in the target repo or your separate signals repo, whichever was resolved) — and remind them this is meant to be copy-pasted into Slack, with the demo asset (if any) attached manually.

## Launch mode workflow

1. **Group `shipped-changes.json`'s `changes[]` the same way pre-release mode does (step 1 above)** — but launch mode's structure differs: instead of "What's Included," use "What it is" (one paragraph, capability-grouped) and "How it works" (a bulleted list of the mechanics, still in plain language, not file paths/commit shas).

2. **Read `metric-proposals.yaml`** and pull each `proposals[].primary_metric` and `guardrails[]` tied to this release's changes (matched via `change_id`). Classify: a metric backing a change judged central to the launch is "Primary," everything else measured is "Secondary" — `metric-proposals.yaml` has no primary/secondary flag of its own, so if this classification isn't obvious, ask the human which metric they consider primary for this announcement rather than inventing the split silently. While asking, also optionally ask the human for a short qualitative target characterization per metric (e.g. "weeks → days") — not a numeric baseline/target, since neither `metric-proposals.yaml` nor the brief carries those values. Optional, no assumed default: if the human doesn't provide one, omit it, same ask-sense-check-omit-if-absent pattern used for `plan_gating`/demo asset elsewhere in this file.

3. **Write a "Why it matters" paragraph** using the brief's `why_it_matters` field, extended with the quantified problem statement if the human provided one when confirming that field (e.g. a stated rate/variance/cost figure). This is the section real examples show carrying actual numbers, not a restated feature description.

4. **Write `announcement-launch.md`** into `<resolved-root>/signals/releases/<release-id>/`, in this shape:

   ```markdown
   # Just Launched: {title}

   I'm excited to share that {title} is now live! {one-sentence summary of what it enables}.

   ## What it is:
   {one paragraph, capability-grouped summary}

   ## Why it matters:
   {why_it_matters paragraph from step 3}

   **Primary metrics we're tracking:**
   - {metric name}{if a target phrase was supplied: " (target: {target phrase})"} — {primary_metric.definition}

   **Secondary metrics:**
   - {guardrail/other metric name}
   [... one bullet per classified metric ...]

   ## How it works:
   - **{mechanic 1}**: {one or two sentences}
   - **{mechanic 2}**: {one or two sentences}
   [... from step 1's capability grouping ...]

   {If rollout is present: "Rolled out starting {rollout.starts}{if rollout.ramp: ", ramping {rollout.ramp}"}." Otherwise omit.}

   {If a demo asset was resolved: "📎 Attach {demo filename} from this folder when posting." Otherwise omit.}

   Kudos to the following for their contributions to this significant feature: {credits, @-mention style}

   {If stakeholders is present: "FYI {stakeholders, @-mention style}" Otherwise omit.}
   ```

5. **Update `announcement-brief.yaml`** with any newly-confirmed values.

6. **Tell the user the saved path explicitly** — the full resolved destination, as in pre-release mode — with the same copy-paste-into-Slack reminder.

## Hard rules

- Never invent business-impact numbers, metric names, or quotes not present in `shipped-changes.json`, `metric-proposals.yaml`, or the confirmed brief — if a section has nothing real to say, write the plainest true sentence available rather than dressing it up.
- Never silently accept a seeded/derived value (credits, why_it_matters, demo) without presenting it to the human for confirmation first, per the Inputs section's sense-check rule.
- Never block on having a demo asset, plan-gating info, or a rollout timeline — these are all optional; omit the corresponding line/section instead of stalling.
- `writing-release-notes`' "For stakeholders" paragraph is untouched by this skill — this is an additional artifact, not a replacement.

## Gate

Both output files are terminal, human-facing artifacts — nothing later in the ship-to-signal pipeline reads them, which is what "no pipeline gate" in the header line means. It is not a hands-off workflow: reaching either output already ran through several human-confirmation checkpoints along the way (narrative fields, credits, demo asset choice, metric classification). Tell the user to review the finished draft once more before posting to Slack. This does not apply to a `.spec.ts` file the Demo asset section may have generated via `/playwright-generator` — that lives in `session-recorder`'s own session folder and is real, reusable test code, independent of anything else this skill does with it.
