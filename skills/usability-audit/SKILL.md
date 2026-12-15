---
name: usability-audit
description: >
  Simulates how a specific audience persona experiences a prototype URL,
  producing a SUS score, PURE friction walkthrough, Nielsen heuristics
  report, Platform Navigation Signals, and Event Instrumentation Observed
  findings — plus a saved readiness-findings.yaml, an optional rendered
  HTML report.

  Trigger when the user:
  - Says "run a usability audit", "usability test on...", "audit this for [persona]"
  - Asks "how would [persona] experience this" or "test this from [persona]'s perspective"
  - Shares a prototype URL and asks for a usability/UX report, SUS score, or friction analysis
  - Says "persona test", "audience simulation", "synthetic usability test"
  - Says "Mode A", "Mode B", or "subagent mode" in the context of a usability run
  - Says "Mode C", "code-based audit", or "audit from source code" (no browser access needed)
  - Says "replay a recorded session", "run [persona] against this session-recorder recording", "how would [persona] react to this session", "session replay audit", or "Mode D"
version: 2.10.0
---

## What this skill does

Simulates a specific audience persona using a prototype, end to end, and reports:

- **SUS score** — the standard System Usability Scale (0-100).
- **PURE friction walkthrough** — a step-by-step think-aloud narrative rated for friction.
- **Nielsen heuristics** — all 10, scored.
- **Platform Navigation Signals** — how findable/discoverable the tested surface is through the platform's own navigation, not just the page in isolation.
- **Event Instrumentation Observed** — which analytics events the persona's walkthrough actually triggered, as observed during the run, not validated against a tracking plan.

Output: a research report a designer, engineer, or PM can act on, plus a copy-paste summary, a saved `readiness-findings.yaml` for downstream skills (`framing-metrics`, `designing-experiments`) to read, and an optional rendered HTML version.

---

## Execution modes

The mode determines **who runs the walkthrough and how** — not which methodology is used. The same PURE + SUS + Nielsen methodology applies in all modes.

**Mode A — Inline (default)**
You (Claude, in the current session) simulate the persona and walk through the product directly. Recommended for single-persona runs, quick iteration, and any run where session isolation between personas isn't required. Default unless the user specifies otherwise.

*How to execute:* Proceed directly to Step 0. Steps 0–5 are your complete instructions.

---

**Mode B — Subagent per persona**
Each persona runs as a separate, isolated sub-agent with its own context window. There is no shared context between personas — findings from one persona cannot influence another's walkthrough. Use when: running multiple personas in a single trigger, parallel execution is desired, or strict per-persona isolation is required. Mode B never runs without the user's go-ahead — either they ask for it directly, or they say yes to the proactive offer below. Silently switching into Mode B on your own judgment, without either, is not allowed.

**Proactively offer Mode B — as a question, not a silent switch — when a single trigger implies more than one independent check**: testing several personas against the same update, or several distinct concerns (e.g. "check timezone, presets, and mobile view") that don't need to share context with each other. A real session's own usage data showed exactly this pattern running sequentially in the main thread, across many separate re-test cycles, instead of being parallelized — ask once, up front, whether to run it as Mode B, rather than defaulting to one check after another and only ever reaching for Mode B if the user happens to think to request it unprompted. The user's "yes" to that offer is what satisfies "explicitly request" above; the offer itself is not.

*How to execute Mode B:*

1. **Confirm the persona list.** Read the frontmatter (`id`, `name`, `role`) of every file in `${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/personas/*.md`. Present the list and confirm which personas to run, or run all if the user specified.

2. **For each persona, dispatch a separate Agent tool call.** Each agent receives:
   - The full content of that persona's `.md` file (paste it inline — the subagent must not need to look it up itself)
   - The URL, viewport, and JTBD/focus scope (if any)
   - These instructions verbatim: *"You are running a usability audit as [Persona Name]. Read the SKILL.md at `${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/SKILL.md` in full — resolve `${CLAUDE_PLUGIN_ROOT}` to the actual path before using it (e.g. via `echo $CLAUDE_PLUGIN_ROOT`) since a dispatched subagent doesn't inherit the orchestrator's variable expansion. Then execute Steps 2–5 exactly as written, using only the persona data provided here. Do NOT read any other persona files. Do NOT refer to any prior run results. Return the full Step 5 report as your output."*

3. **Isolation is absolute.** Do not share one persona's findings with another persona's agent — not in their prompt, not as context, not as examples. Each agent starts with only its own persona data, the URL, and the skill instructions.

4. **Collect and present reports in sequence.** Once all agents complete, present each full Step 5 report in order. Label each with the persona name and mode (e.g., "Mode B — Jordan"). Do not synthesize or cross-reference results unless the user asks for a comparison.

---

**Mode C — Code-based usability audit**
No browser navigation. Read source files (JSX, HTML, CSS, component files) to infer what the experience looks like from code, then run the same PURE + SUS + Nielsen methodology against those observations. Same skill, same output format — different evidence source. All findings carry `Code-inferred` in the Method column.

*How to execute Mode C:*

1. **Step 0**: Collect persona, focus scope, and viewport as normal. Collect the source directory path instead of a URL (ask the user if not provided).
2. **Skip Step 2 (browser capture).** Instead: read the relevant source files — component files, route files, CSS/style declarations — to build a structural understanding of the page. State which files you read and what they reveal about layout, interactive elements, and information architecture.
3. **Steps 3–5**: Execute exactly as in Mode A, but ground every observation in what you read from the code. Every friction point and Nielsen finding must cite the specific file and line or pattern that supports it. All findings use `Method: Code-inferred`.
4. **Confidence caveat**: Include this note in the report header — *"Mode C: findings are code-inferred. Dynamic behavior, loading states, error states, and any runtime-only interactions may not be reflected."*

> **Mode C vs. a design-system compliance check:** Your design-system compliance check (component and visual-token consistency), if you have one, is a separate tool that may also be run as part of a full audit, but it is not Mode C. Mode C is a usability audit run against source code. They can be run together but are independent.

---

**Mode D — Recorded Session Replay**
No live browser, no source code. Takes a `session-recorder` session folder (screenshots + `events.jsonl` + `meta.json`) and has the persona react to a human's already-recorded path through the product — two independent signals per step instead of one: whether this persona would have *found* the human's next action (Discoverability), and how they'd *react* to it (Friction — same meaning as every other mode's Friction column). The persona never drives in this mode; every report states that explicitly. Use when: you have a recorded human session (bug repro, exploratory test, demo) and want to know how a specific target persona would have experienced that same path, or want to compare how several personas would each react to one recording.

**Dependency note**: `session-recorder` is an optional external plugin, not part of this repo — Mode D only applies if you already use it to record sessions; without it, skip Mode D and use Mode A/B/C instead. No browser MCP needed for this mode — only `Read`/`Bash`/`Glob` against the fixed path `~/Library/Application Support/session-recorder/sessions/<profile>/<slug>/`.

**Human-only scope**: session-recorder events carry a `source` field (`human`/`agent`/`test`). Mode D only reacts to events where `source === "human"` — the whole premise is a human's path, not an agent's. If a session has zero human-sourced primary events, refuse: *"This session has no human-driven segments to replay — did you mean Mode A/B live, or is this the wrong session?"*

**Privacy**: never surface literal input values in the report, even when technically recoverable from a `network-response` payload — describe field interactions structurally only (which field, in what order, filled or not). This matches session-recorder's own privacy-by-design intent (password/OTP fields are skipped at capture).

*How to execute Mode D:*

1. **Locate the session.** If the user gave a path or slug, use it. Otherwise find the most recently modified session:
   ```bash
   find "$HOME/Library/Application Support/session-recorder/sessions" \
     -name "meta.json" -exec stat -f "%m %N" {} \; 2>/dev/null | sort -rn | head -5
   ```
   Print: **Session**: `<slug>` | **Profile**: `<profile>` | **Intent**: `<intent>` | **Duration**: `<Xs>` | **Events**: `<N>` | **Truncated**: `<yes/no>`. If truncated is `yes`, carry that into the report header (step 9) as an explicit sentence: *"walkthrough covers only what was captured before truncation."*

2. **Collect persona(s).** Same catalog and prompt as Step 0 (`${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/personas/*.md`). Mode D supports multiple personas against one session — dispatch each as an isolated Agent-tool subagent, reusing Mode B's isolation guarantee (no cross-persona sharing of findings). Since Mode D has no Step 2 (browser capture), the dispatch instruction must say *"execute Mode D's steps 3–9 below exactly as written"* rather than Mode B's "Steps 2–5" (which names a step that doesn't exist here). Label each report `Mode D — [Persona Name]`.

3. **Viewport**: don't choose one — infer it from screenshot pixel dimensions. This is the only path today: session-recorder's `meta.json.viewport` field is currently always `{width: 0, height: 0}` in both the extension and CLI — a session-recorder limitation, not a Mode D choice. If dimensions vary mid-session, report a range: *"viewport varied during recording (390×844 → 1024×768 partway through)."*

4. **Focus/JTBD**: default to `meta.json`'s `intent` field. If it's blank, proceed without a pre-filled focus — same as Mode A's existing silent-skip behavior when no focus is given. Do not prompt. If `intent` was blank, apply Step 3's two-question Inconclusive test before defaulting to a Failure/Success classification — a blank `intent` alone doesn't force `Inconclusive`, but it's the signal to check for it.

5. **Build the minimal step index** before touching anything else in the event data. Parse `events.jsonl` in one pass via bash/python — never the Read tool directly, it truncates past 2,000 lines:
   ```bash
   python3 -c "
   import json
   events = []
   for line in open('$SESSION_DIR/events.jsonl'):
       line = line.strip()
       if not line: continue
       obj = json.loads(line)
       e = obj.get('event', obj)
       events.append(e)
   print(json.dumps(events))
   " > /tmp/mode_d_events.json
   ```
   Filter to `tier == "primary"` and `source == "human"`, then sort the filtered events by `monotonicTs` ascending — file order in `events.jsonl` is not guaranteed to be chronological. Build an ordered step list, in that sorted order — one entry per matching event — with its screenshot reference where one exists. Every human-sourced primary event gets a step, screenshot or not; a missing screenshot only changes what evidence backs that step's verdicts later (tag it `Screenshot unavailable — judged from event data only`).

   At this point, do not read ahead into a navigation-path summary, run behavioral-pattern detection, or build the checkpoint index — that's step 7 below, and it must not happen yet. Doing it now would let the model see where the session ends up before judging whether the persona would have found each step along the way — the entire point of the ordering below.

   If human coverage is thin (mostly agent/test with a few human events), note the ratio in the header: *"Only X of Y primary events are human-sourced — Discoverability/Friction judgments are limited to those."* If a human segment is interrupted by an agent/test segment (via a `source-change` event) and resumes later, record the skipped event-ID range for step 8's marker.

6. **Discoverability pass — sequential, blind.** Process the step list from step 5 in order. For each step, open only that step's screenshot (if any) and judge: would this persona, having seen only steps 1..N, have known to take this next action? Record 🟢 Found it / 🟡 Would hesitate / 🔴 Would not find it. Do not read ahead — no later screenshot, no session-wide summary exists yet at this point, by construction. The first step has no preceding step to compare against — judge it against the persona's cold-landing expectations on the session's starting page, the same baseline Mode A already uses for an opening navigation.

   Residual risk, stated plainly: this ordering is a mitigation, not a hard guarantee — everything still runs in one continuous context, and nothing technically stops a later step from revising an earlier verdict. This is the same instruction-discipline trust model Mode B's isolation already relies on. If a Discoverability verdict changes after step 7 below, that's a signal worth surfacing, not silently allowing.

7. **Full-timeline behavioral scan — only now.** Build the complete picture: navigation path, and pattern detection for stuck-on-element (same target clicked 3+ times with no navigation/dom-settled between), rage sequence (3+ clicks within 2s across different elements), silent form failure (`submit` with no `navigation`/`dom-settled` within 3s), long hesitation (>8s between `dom-settled` and next click), back-navigation, and repeated Escape (3+ `keyboard-nav` with `key: "Escape"` within 30s — check detail-tier events for this one). Also build the checkpoint index: a checkpoint attaches to the step for the nearest preceding human-sourced primary event, by event ID; if none exists (checkpoint sits before any human action), exclude it and note why.
   - Tier-1 technical defects (HTTP 4xx/5xx `network-response`, `js-error`, `console-error`) still get surfaced, but as a Friction Points entry with cause tag `System defect (persona-independent)` — not as a Discoverability/Friction judgment, since a 500 error fails every persona equally.
   - Incognito flag: if the session has many primary events but zero `network-response` events at all, note in the header that this may be an incognito recording (session-recorder captures no network events there) and that defect detection above isn't exhaustive for this session.
   - Uncitable visible defect: if a persistent issue is visible on screen but no event exists to cite for it, note it as page-level context in the report header rather than forcing the `System defect` tag onto an unrelated row.

8. **Fill in Friction, Why, Fix, and render the table.** Using step 7's evidence, complete each step's `Friction` rating (🟢/🟡/🔴 — same scale and meaning as every other mode's Friction column), `Why` (persona-specific trait / `interaction-standards.md` rule / `System defect (persona-independent)`), and `Fix` (same standard as every other mode). If a checkpoint attached to this step and its note disagrees with the persona's own verdict, add a line under the row: `⚠️ Disagreement: [Persona] rated 🟢 — human's checkpoint says otherwise.` If a human→agent→human gap exists at this point in the sequence (from step 5), render it as its own line between rows: `— [N events skipped: agent-sourced segment] —`.

   Table columns: **Recorded action** (what the human did, from the event, not paraphrased — but never a literal input value, per the privacy rule above) | **Discoverability** (🟢/🟡/🔴, from step 6) | **Friction** (🟢/🟡/🔴, from this step) | **Why** | **Fix** | **Time cost** (`Human: Xs actual` from event timestamps `· [Persona] est: Ys` attribute-based estimate, same method as every other mode).

9. **Output the report — same as Step 5, with these deltas** (everything else — Nielsen heuristics, "What this means," Audit Summary — is unchanged):
   - PURE table gains the `Discoverability` column (step 8) — inserted between "Recorded action" and "Friction." The existing `Friction` column keeps its name and meaning unchanged.
   - Report header gets two mandatory sentences: *"Actions below were performed by the human who recorded this session. [Persona] did not drive this session — the Discoverability and Friction columns are [Persona]'s evaluation of what they're watching."* and *"Mode D: SUS and Nielsen scores reflect [Persona]'s evaluated impression of the system as demonstrated by this recording, informed by their own discoverability judgment and the human's actual outcomes — not hands-on interaction."*
   - Friction Points Method column gains a fourth value: `Replay-observed`.
   - Platform Navigation Signals' Findability verdict: `Clear` only if every step's Discoverability was 🟢; `Partial` if any 🟡 with no 🔴; `Blocked` if any 🔴 — unless the sole 🔴 wasn't on the critical path to the focus JTBD, in which case downgrade to `Partial` with an explicit sentence naming which step and why it doesn't count as blocking.
   - Known accepted gap: a step where Discoverability is 🔴 but Friction is 🟢 is invisible to `skills/eval/SKILL.md`'s current extraction rule (it only reads `Friction`). Accepted for this version; not a blocker.

> **Mode D vs. session-analyzer:** `session-recorder`'s own `/session-analyzer` skill mines the same kind of session for engineering defects and files tickets — that is a different job for a different reader. Mode D does not file issues, build Gist bundles, or touch session-recorder's `profiles/`. It produces the same kind of report every other usability-audit mode does.

---

> **Note on JTBD-driven navigation:** navigating the live product from a root URL to accomplish a specific job is a *walkthrough approach*, not a separate execution mode. It can be used in either Mode A (inline, you navigate as the persona) or Mode B (the persona's sub-agent navigates). Earlier documentation referred to this as "Mode B" — that label was incorrect and has been retired.

> **Guardrail for live navigation:** during any JTBD-driven walkthrough, never click a control that submits, purchases, pays, checks out, deletes, publishes, sends, or otherwise commits/mutates real data — narrate the likely outcome instead of triggering it, then continue the walkthrough from that point. This applies even if the destructive-looking control is the only path forward for the persona's job.

---

## Step 0 — Collect input

**URL**: if the user already provided one, use it. Otherwise, check this project's `CLAUDE.md` (already loaded into your context for whatever project you're running in — re-read it if you're not confident it's current) for a documented local dev server URL or port. Many prototype repos state this explicitly (e.g. "Vite runs on port 3002"). Do **not** read `.env` or any other environment file to find a URL — the risk of exposing unrelated secrets isn't worth the convenience. If `CLAUDE.md` doesn't give a clear answer, ask:

> "What's the prototype URL? You can also tell me which persona to test with (see below), and an optional focus area to narrow the walkthrough."

**Persona**: list the available personas by reading the frontmatter (`id`, `name`, `role`) of every file in `${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/personas/*.md`, and ask which one to simulate. If the user doesn't want to pick one, use `${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/personas/generic.md`.

**Focus (optional)**: if the user gives a specific flow or use case, scope the entire walkthrough to it.

**Viewport**: determine the viewport for this run using this priority order:

1. If the user's prompt includes "mobile" or "mobile mode" → set `390×844` (iPhone 14 Pro)
2. If the user's prompt includes "desktop" or "desktop mode" → set `1440×900`
3. If the loaded persona has `mobile_first: true` in frontmatter → set `390×844` and announce:
   > "[Persona name] is a mobile-first persona — defaulting to mobile viewport (390×844). Say 'desktop mode' to override."
4. If the persona has no `mobile_first` field but one or more of their JTBDs are tagged `[mobile]` → prompt once:
   > "[Persona name] has [N] mobile-context JTBD(s) marked `[mobile]`. Running the full session at desktop (1440×900). The mobile-tagged JTBD(s) will be flagged in the report for a separate mobile run."
   Then proceed at desktop — do not switch viewports mid-session.
5. Default (no signals): `1440×900`

Record the viewport setting. It appears in the report header and the Audit Summary.

Do not ask for anything else.

---

## Step 1 — Load the persona

Read the selected persona file in full. Attribute levels use this scale throughout: **tech ability** and **design expectation** — 1 = low, 5 = high. **Price sensitivity** — 1 = happy to pay, 5 = highly reluctant to pay. **Time investment** — 1 = wants it done fast with minimal effort, 5 = willing to invest significant time. **AI openness** — 1 = resistant/skeptical, 5 = fully embraces AI.

**If the persona file has a `payment_shape` and/or `commerce_shape` block**, read `discriminator-calibration.md` now — before Step 3, not during it. It translates each pinned value into what this persona would concretely expect to see, notice as wrong, or be confused by. A persona with neither block skips this entirely; nothing here changes how those personas run.

State which persona you're using before proceeding:

> "Testing as **[name]** ([role]) — persona v[version]."

---

## Step 2 — Capture the prototype

Use browser tools to open and capture the page:

1. **Resize the browser viewport** to the setting determined in Step 0 — do this before navigating
2. Navigate to the URL
3. Wait for the page to fully load (wait for network idle or a 2-second pause)
4. Take a **full-page screenshot**
5. Take an **accessibility snapshot** — structural/semantic content for the walkthrough

Announce the capture: `"Captured at [width]×[height] ([mobile/desktop])"`

If the page requires a password, ask the user for it and handle the auth form before capturing.
If the URL is localhost or a local network address, proceed without DNS-level validation.

**Reuse the browser session across repeated re-test cycles of the same persona — never across personas.** In Mode A, if this exact persona's own earlier run in the current session already opened and authenticated a browser for this target (a prior re-test after a fix landed), reuse that same open session/tab for this capture instead of relaunching the browser tool from scratch — a real session's own usage data showed a browser-launch tool invoked only twice explicitly but driving 10% of a week's entire token spend, because each invocation re-ran auth, a full profile reset, and navigation from scratch. Only do a fresh launch when there's no already-open session for this persona and target, or the existing one's auth has actually expired. **This never applies in Mode B**: each persona's subagent starts with no visibility into any other session's state (per Mode B's own isolation rule above) and must open its own fresh browser context — reusing a session across personas would leak one persona's page/cookie/scroll state into another's supposedly-isolated capture, which is a correctness bug, not a savings.

---

## Step 3 — Persona walkthrough (PURE-style)

Read `${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/interaction-standards.md` before this step — it's the reference for what counts as a standard vs. non-standard interaction pattern on this page.

Walk through the primary flow (or the focus area, if one was given) **as the persona from Step 1** — a think-aloud narrative: what they look for, what they click, what they see, what confuses them, whether they succeed. Calibrate every reaction by the persona's attributes — a low tech-ability persona won't recognize non-standard UI patterns (hamburger menus, overflow icons); a high price-sensitivity persona will hesitate at unclear costs; a low design-expectation persona won't be bothered by a plain layout that a high design-expectation persona would reject outright. **If Step 1 flagged a `payment_shape`/`commerce_shape` position, calibrate by it the same way, folded into the same reasoning** — not a separate section. A persona with `channel_topology: single_channel` has no mental model for cross-channel anything and would be confused, not reassured, by a channel-comparison view; a persona with `connectivity: high_volume_peak` cares more about whether the interface keeps up during a rush than whether it has every feature. See `discriminator-calibration.md` for the full translation per dimension.

**Screenshot each step.** Whenever an action in this walkthrough moves the persona to a new view or state — a click, a navigation, a form submission that changes what's visible — capture a screenshot before continuing (same tools as Step 2), saving it to `.ux-report-tmp/shot-{persona-id}-{NN}.png` (relative to the current working directory; the persona's own `id`, from Step 1) with an incrementing two-digit number — a cwd-relative path is more likely to fall inside a sandboxed browser tool's allowed workspace roots than `/tmp`, and this naming keeps concurrent Mode B subagents from colliding on the same temp path or losing attribution once screenshots are moved in Step 6. If the capture tool doesn't support saving to that path, proceed without it and note the gap rather than blocking the walkthrough. This applies the same way regardless of whether this walkthrough is running inline (Mode A) or inside a Mode B subagent — Step 3 doesn't branch by mode. If the walkthrough never leaves the view already captured in Step 2, no additional screenshots are needed. Note which walkthrough row each screenshot belongs to as you capture it — Step 5's table cites it inline against that exact row, not in a separate list.

Rate **every step** with a friction level (PURE method):
- **Level 1 (Green):** accomplished easily — low cognitive load, or a known/standard pattern.
- **Level 2 (Yellow):** notable cognitive load, but accomplished with some effort.
- **Level 3 (Red):** difficult — significant cognitive load or confusion; this persona would likely fail or abandon here.

For every Level 2 or 3 step, name **why**: is it because this persona specifically lacks the trait needed to breeze through it (persona-specific), or because the page itself violates a rule in `interaction-standards.md` (cite the specific rule)? Both are worth surfacing, but they imply different fixes — one is "this persona needs more guidance," the other is "this page needs to change."

Two more cause values exist for findings that don't fit either of those: **`Prototype gap`** — the issue is an artifact of how the current test/demo/mock environment happens to be configured (a stand-in persona-switcher, a seeded fixture, a feature flag currently gating the environment to non-final behavior that will differ once the flag is removed) and would not persist once that configuration is replaced with the real thing — not a property of the actual interaction/UI design. If you can't verify whether a value would actually differ once real (e.g. you lack backend/business-logic visibility), say so in the Why column rather than defaulting to this tag automatically. **`Recording artifact (tooling limitation)`** (Mode D only) — the issue traces to a known limitation of the session-recorder tool itself (e.g. `meta.json.viewport` always reporting `{0,0}`, see Mode D step 3) rather than the product, the persona, or the environment being tested — a bug in the capture tool, not in what it captured.

**Before writing "this control doesn't work" or "this is broken," check whether a lack of visible change could be a legitimate response to the current state** — a filter falling back to a wider range because the narrow one is empty, a button that's a no-op because its precondition isn't met, a tab that looks identical to another because the underlying data happens to be the same right now. Asserting a code defect you haven't actually confirmed is itself a finding-quality problem, not a harmless simplification. This does **not** mean drop the finding if the mechanism turns out to be intentional — the two questions are separate: *does the code do what it was built to do* (a claim you often can't verify from the browser alone, and shouldn't assert either way without evidence) and *does the interface signal clearly enough for this persona to tell "correctly substituted" apart from "broken"* (a claim you can observe directly, every time). A control that stays visibly selected while silently showing different data than what it claims to, with no stronger signal than a caption a low-tech-ability or time-starved persona could easily miss, **is** a real finding on the second question alone — usually a `Interaction-standard violation` citing Nielsen #1 (visibility of system status) — regardless of how the first question resolves. Write the finding as what you actually observed (a control whose selected state doesn't match what's displayed) rather than a diagnosis you haven't verified (the control is broken); the fix follows from the observation, not from a guess about the cause.

Then also name **the fix**: the specific component and the specific copy, value, or pattern that would resolve it — not just the gap. "No tips tile exists" is a diagnosis; "add a Tips tile to the KPI row showing tonight's tip total" is a fix. If more than one option would work, pick one and say why briefly, rather than listing several and leaving the choice open.

**Interaction time tracking:** For every step that involves an explicit interaction (a click, a form fill, a navigation decision, a wait), estimate the time cost in seconds for this persona's attributes. Use specific estimates where observable (e.g., "date picker: 2 clicks + calendar navigation ≈ 30–45s for tech-2/5") or qualitative ranges (Short: <5s / Medium: 5–30s / Long: >30s) when an exact estimate cannot be grounded. Accumulate these into a **running total** at the end of the walkthrough table. This is not a pass/fail gate against a fixed budget — it is evidence the reader uses to evaluate the interaction cost against the JTBD's time expectations.

Classify the overall task outcome. First check whether there's a legible outcome to classify at all — ask these two questions, in order:

1. **Is there a discernible goal?** Either an explicit JTBD was given, or the observed actions cohere into a recognizable pursuit of something (a systematic search for specific information, a form being filled toward completion, an active comparison across views). Unstructured exploration with no throughline — open something, back out, open something else, back out, no consistent target — has no discernible goal.
2. **If yes: is there enough evidence to say whether that goal was met, partially met, or blocked?** A goal doesn't need a literal save/submit step to be judgeable — an information-lookup JTBD (e.g. "confirm tips split," "identify the underperforming location") is fully judgeable once the persona has looked everywhere the information could plausibly be. A form clearly being filled with real intent, where the walkthrough cuts off mid-fill with no save, no cancel, and no error, is not judgeable.

**If either answer is "no": Inconclusive.** The walkthrough ends before any task's outcome is legible — not a verdict on the system or the persona. State plainly in "Why this rating" that no task's outcome was legible. `Inconclusive` never takes a cause tag.

**Optional — observe analytics events firing during this walkthrough.** Read `UX_CAPTURE_EVENTS` from the shell environment; if it isn't `1`, skip this and don't mention it in the report at all. If it is `1`:

1. If a `signals/tracking-plan.yaml` exists in the target (code) repo — the tracking plan stays code-adjacent even when other artifacts live in a separate signals repo — read its `events[]` names — these are what to look for. If it doesn't exist, proceed without a reference list; you'll only be able to report what you see, not what's missing.
2. Once, at the end of this walkthrough (not per-step — network requests are cheap to list but this skill already has a documented cost problem from over-calling browser tools; one check covers the whole walkthrough): list network requests on the current page (`list_network_requests` with `includePreservedRequests: true` for chrome-devtools-mcp, or `browser_network_requests` for Playwright). This only covers roughly the last 3 navigations — say so if the walkthrough had more than that, rather than implying full coverage.
3. Filter to requests that look like analytics/tracking calls (URL containing something like `track`, `collect`, `event`, `beacon`, or whatever pattern this specific target's own network traffic actually shows — don't assume a fixed list of URL shapes). For each, inspect the request body/query string (`get_network_request` with `part: "request-body"`, or the Playwright equivalent) for an event-name-carrying field and check it against the tracking-plan names from step 1.
4. Report which tracking-plan events were **observed firing** and which were **not observed** — and say plainly that "not observed" means *this walkthrough didn't trigger it or the capture missed it*, not "confirmed broken." This is a best-effort browser-side observation, not a warehouse-side confirmation — a warehouse-side check (see the `validating-event-instrumentation` skill, if installed) is the tool for actually confirming an event reaches the warehouse, if that level of certainty is needed.

**Otherwise, classify and tag the cause:**
- **Complete Success:** persona completes the task with no error, as expected. No cause tag needed.
- **Modified Success (cause):** persona completes the task, but after errors, backtracking, or confusion.
- **Failure (cause):** persona is unable to complete the task at all.

For Modified Success and Failure, `(cause)` names whichever cause your own "Why this rating" paragraph already identifies as the dominant driver — write that paragraph first, then name its cause here; don't compute the tag separately from what you already wrote. Use whatever cause vocabulary the walkthrough's own findings already establish (e.g. `Persona-specific`, `Interaction-standard violation`, `Prototype gap`, or Mode D's `System defect (persona-independent)`) — don't force it into a fixed list. If more than one cause meaningfully contributed and the prose doesn't already single one out, fall back to: whichever cause is behind the single most severe (🔴, or 🟡 if no 🔴 exists) contributing finding; if that ties, whichever cause appears in more contributing findings; if that also ties, name both (e.g. `Failure (Persona-specific + Interaction-standard violation)`). The severity step compares only findings at the walkthrough's own highest severity tier present (only 🔴 findings compete if any exist, only 🟡 findings compete if no 🔴 exists); the count step, if reached, counts across all cause-tagged findings in the report regardless of severity, not just the tied top-severity ones. Findings with no cause tag of their own don't count toward this fallback either way, nor do findings tagged `Prototype gap` (a test-harness artifact, not a real product cause).

---

## Step 4 — Score

### SUS (System Usability Scale)

Rate each of the 10 standard items 1–5 (Strongly Disagree–Strongly Agree), based on what you observed in the Step 3 walkthrough — not a generic guess:

1. I think that I would like to use this system frequently.
2. I found the system unnecessarily complex.
3. I thought the system was easy to use.
4. I think that I would need the support of a technical person to use this system.
5. I found the various functions in this system were well integrated.
6. I thought there was too much inconsistency in this system.
7. I would imagine that most people would learn to use this system very quickly.
8. I found the system very cumbersome to use.
9. I felt very confident using the system.
10. I needed to learn a lot of things before I could get going with this system.

**Scoring:** odd items contribute `rating − 1`; even items contribute `5 − rating`. Sum all 10 (range 0–40), multiply by 2.5 → final score, 0–100.

### Nielsen heuristics

Score all 10, **1–5 where 5 = no violation observed, 1 = severe violation** (higher is always better — do not invert this):

1. Visibility of system status
2. Match between system and the real world
3. User control and freedom
4. Consistency and standards
5. Error prevention
6. Recognition rather than recall
7. Flexibility and efficiency of use
8. Aesthetic and minimalist design
9. Help users recognize, diagnose, and recover from errors
10. Help and documentation

For any heuristic scored 1, 2, or 3, also name the fix: the specific component and the specific copy, value, or pattern that would resolve it — the same standard as Step 3's Fix column, not a restatement of the violation. If the same underlying issue already has a fix named elsewhere in this report (e.g. in the PURE walkthrough), it's fine to point to it by name rather than repeat it verbatim — but say what the fix is, not just where to find it.

### Friction points

Extract directly from Step 3's Level 2/3 steps — do not invent a separate list. Each friction point carries its severity (2 or 3) and its cause tag — `persona-specific`, `interaction-standard violation` (with the specific rule cited), `prototype gap`, `system defect` (Mode D only), or `recording artifact` (Mode D only) — per the definitions in Step 3.

---

## Step 4a — Platform Navigation Synthesis

Run this step **after** Step 4 scoring, using only evidence observed during Steps 3 and 4. These are synthesis questions — do not answer them speculatively before the walkthrough has happened.

Answer each of the four signals with a verdict and a specific moment from the walkthrough as evidence. If there is no relevant evidence, say so explicitly rather than inferring.

**1. Findability** — Without being told where to go, could the persona identify where to start their job?
- `Clear` — persona oriented themselves without backtracking
- `Partial` — persona found the right place eventually but with confusion or wrong turns
- `Blocked` — persona could not find where to perform their job

**2. Data trust** — Did the persona encounter any moment where they were unsure whether what they saw was current, complete, or the right source of truth?
- `Trusted` — data felt authoritative throughout
- `Questioned` — at least one moment of "is this right / is this up to date?"
- `Doubted` — persona would not rely on what they saw to make a business decision

**3. Context clarity** — Did the persona know at any point whether they were in the right tool for their job, or whether they should be somewhere else?
- `Clear` — persona never felt lost between tools
- `Uncertain` — at least one "is this where I should be doing this?" moment
- `Lost` — persona could not tell what this tool does vs. another surface in the same product

**4. Recovery** — When the persona got stuck or landed somewhere wrong, was there a clear path back to where they needed to be?
- `Easy` — back/home paths were obvious
- `Effortful` — persona had to think to find their way back
- `None` — no clear recovery path; persona would abandon or start over

These four verdicts appear in the report as the **Platform Navigation Signals** section.

---

## Step 5 — Output the report

**This format is mandatory and must be followed exactly on every run. Do not summarize, reorder, or omit any section.**

---

## Usability Audit — [Page Title] — as [Persona Name]

> [One sentence in plain language explaining the headline finding — the single biggest thing that helped or hurt this persona's experience. Name the specific thing, not "some friction was found".]

**SUS Score: X/100** · *[General page — all JTBDs / JTBD-scoped: "[job description]"]*
**Task outcome: Complete Success / Modified Success (cause) / Failure (cause) / Inconclusive (reason)**
**Viewport: [390×844 mobile / 1440×900 desktop]**

---

### Why this rating

[2-3 sentences. Connect the SUS score and task outcome to specific moments in the walkthrough. What single step, if fixed, would move this persona from struggling to succeeding? Write this so it stands alone — a reader who skips everything else should understand the rating from this paragraph.]

---

### PURE Friction Walkthrough

If Step 3 captured a screenshot for this row, append it to the **What [Persona] did** cell as a markdown image citing the exact filename Step 6 will move it to: `![short description](screenshots/step-{persona-id}-{NN}.png)` — the same `{NN}` Step 3 assigned when that screenshot was taken. Rows with no screenshot (no state change occurred) leave this out entirely; don't cite a screenshot that wasn't actually captured for that row.

| Step | What [Persona] did | Friction | Why | Fix | Time cost |
|---|---|---|---|---|---|
| 1 | [action/observation] ![optional screenshot](screenshots/step-{persona-id}-{NN}.png) | 🟢/🟡/🔴 | [persona-specific / cites interaction-standards.md rule] | [Required for 🟡/🔴 — specific component + specific copy/value/pattern. Leave blank for 🟢.] | Short / Medium / Long / ~Xs |
| … | | | | | |
| **Total** | | | | | **~Xs cumulative** |

---

### Nielsen Heuristics · [average score]/5

| Heuristic | Score | Notes | Fix |
|---|---|---|---|
| Visibility of system status | X/5 | [specific finding tied to this page, not generic] | [Required for scores 1-3 — specific component + copy/value/pattern, or name the fix already given elsewhere. Leave blank for 4-5.] |
| Match between system and the real world | X/5 | | |
| User control and freedom | X/5 | | |
| Consistency and standards | X/5 | | |
| Error prevention | X/5 | | |
| Recognition rather than recall | X/5 | | |
| Flexibility and efficiency of use | X/5 | | |
| Aesthetic and minimalist design | X/5 | | |
| Help users recognize, diagnose, and recover from errors | X/5 | | |
| Help and documentation | X/5 | | |

---

### Friction Points · [X found]

| Severity | Point | Cause | Method |
|---|---|---|---|
| 🔴/🟡 | [what happened] | Persona-specific ([trait]) / Interaction-standard violation ([specific rule from interaction-standards.md]) / Prototype gap ([why it's environment-specific]) / System defect (persona-independent) — Mode D only / Recording artifact (tooling limitation) — Mode D only | Interaction-observed / Code-inferred / Structure-inferred |

*Method values: **Interaction-observed** — discovered by navigating the live product; **Code-inferred** — derived from reading source code without navigation; **Structure-inferred** — deduced from page structure or screenshot without interaction.*

*If none: write "No friction points at Level 2 or above — [Persona] moved through the flow without hesitation."*

---

### Platform Navigation Signals

| Signal | Verdict | Evidence | Recommendation |
|---|---|---|---|
| **Findability** | Clear / Partial / Blocked | [Specific moment from walkthrough] | [Required if Partial/Blocked — specific fix. Leave blank if Clear.] |
| **Data trust** | Trusted / Questioned / Doubted | [Specific moment, or "no relevant evidence observed"] | [Required if Questioned/Doubted — specific fix. Leave blank if Trusted.] |
| **Context clarity** | Clear / Uncertain / Lost | [Specific moment, or "no relevant evidence observed"] | [Required if Uncertain/Lost — specific fix. Leave blank if Clear.] |
| **Recovery** | Easy / Effortful / None | [Specific moment, or "not tested — task completed without getting stuck"] | [Required if Effortful/None — specific fix. Leave blank if Easy.] |

*These signals capture whether the persona could find and trust the product, independent of whether the specific features worked. A JTBD can score Green friction while Findability scores Blocked — that means the feature exists but is unfindable.*

---

### Event Instrumentation Observed

*Only include this section if `UX_CAPTURE_EVENTS=1` was set for this run — omit it entirely otherwise, don't leave an empty header.*

| Event | Observed firing? |
|---|---|
| [event name from tracking-plan.yaml] | ✅ Observed / ⬜ Not observed this walkthrough |

*Browser-side observation only, roughly the last 3 navigations — not a warehouse-side confirmation. "Not observed" means this walkthrough didn't trigger it or the capture missed it, not "confirmed broken." For a live confirmation, use a warehouse-side check (see `validating-event-instrumentation`, if installed).*

---

### What this means

| Audience | Implication |
|---|---|
| **Designer** | [1 sentence: what to review or change, if anything, given this persona's specific reaction.] |
| **Engineer** | [1 sentence: what interaction-pattern constraint to be aware of before or during build.] |
| **PM** | [1 sentence: whether this persona's needs are met, and what to communicate/decide next.] |

---

### Audit Summary
*Copy and paste into Slack or your issue tracker:*

```
Usability Audit — [Page Title] — as [Persona Name] ([Role]) · [mobile/desktop]

SUS Score: [X/100]. Task outcome: [Complete Success / Modified Success (cause) / Failure (cause) / Inconclusive — state the reason inline here if Inconclusive, e.g. "Inconclusive — recording ends without a discernible completed goal"].
[One sentence on the headline finding.]

Friction points: [X found, worst severity]. [One sentence on the biggest one, or "none found".]
Platform signals: Findability [verdict] · Data trust [verdict] · Context clarity [verdict] · Recovery [verdict]

Persona: [name] v[version] · Interaction standards: ref v[ref-version] · updated [last-updated]
Run `git pull` in pm-workflow-skills to get the latest personas and standards.
```

---

## Step 6 — Save the report

This step is **mandatory** — unlike Step 7 below, it always runs, with no environment configuration required. Run it once per trigger, after every persona's Step 5 report has been produced (in Mode B and Mode D, after the orchestrator has collected every subagent's output — subagents never write files themselves; both modes dispatch one isolated subagent per persona and return report text as its output, per Step 2/Mode D's own dispatch instructions).

**Before building the folder name below, resolve the destination per `${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md` and state it explicitly:** artifacts live repo-local under `signals/` in the target repo, or in your separate signals repo under your own account if you've configured one. The folder below sits under `signals/` at whichever root that resolution gives — call it `<resolved-root>` — and the same relative path is used in both cases.

1. **Build the folder name.** Take the Page Title used in this run's Step 5 header(s), lowercase it, replace every run of non-alphanumeric characters with a single hyphen, strip any leading/trailing hyphen, and truncate to 40 characters (stripping a trailing hyphen left by the cut) — call this `{target-slug}`. Get the current local date and time as `YYYYMMDD-HHMMSS`. The folder is `signals/ux-reports/usability-audit-{timestamp}-{target-slug}/` under `<resolved-root>` (the target repo in repo-local mode, or your separate signals repo otherwise). If a folder with that exact name already exists, append `-2`, `-3`, etc. until the name is free.

2. **Write the report file(s):**
   - Exactly one persona ran: write its report as `report.md`.
   - More than one persona ran: write each as `report-{persona-id}.md` (the persona's `id` from its frontmatter), plus `combined-analysis.md` — one markdown table, one row per persona, columns `Persona`, `SUS score`, `Task outcome`, `Worst friction point`, `Findability`, `Data trust`, `Context clarity`, `Recovery`, every value copied verbatim from that persona's own report. This file contains no new interpretation, comparison, or commentary beyond that table — if the user separately asks for an actual comparison, that's a normal chat response, not a change to this file. This mechanical table is not the interpretive cross-referencing Mode B's rule warns against (that rule is about unprompted editorial commentary in the chat response, not about a saved data file); it runs regardless of which mode produced the persona reports.

3. **Write `context.md`** — one `- **Label:** value` bullet per item: URL or source path (Step 0), execution mode A/B/C/D (frontmatter), persona(s) + version (Step 1), focus/JTBD (Step 0), viewport (Step 0), `interaction-standards.md` `ref-version` + `last-updated` (Step 3), this skill's `version` (frontmatter), timestamp from step 1 above.

3a. **Write `readiness-findings.yaml`** — one file per trigger (not per persona), a structured export of every persona's findings from this run:

     ```yaml
     spec_version: 1
     source_skill: usability-audit
     skill_version: "{this skill's frontmatter version field}"
     generated_at: "{ISO 8601 timestamp, same moment as the folder timestamp}"
     target:
       url: "{Step 0 URL or source path}"
       page_title: "{Page Title used in this run's Step 5 header(s) — same title used for the folder slug}"
       git_ref: null
     runs:
       - persona_id: "{persona's id, from its own frontmatter}"
         persona_version: "{persona's version, from its own frontmatter}"
         report_path: "report.md"  # or "report-{persona-id}.md" — whichever this persona's report was actually named in step 2 above
         sus_score: {Step 4's SUS score for this persona}
         task_outcome: "{Step 3's task outcome line for this persona, verbatim, including cause/reason}"
         nielsen_avg: {Step 4's Nielsen average for this persona}
         friction_points:
           - severity: "red"  # red | yellow, from the Severity column's 🔴/🟡
             point: "{Point column value}"
             cause: "{Cause column value, verbatim}"
             method: "{Method column value, verbatim}"
         platform_navigation:
           findability: "{Findability verdict}"
           data_trust: "{Data trust verdict}"
           context_clarity: "{Context clarity verdict}"
           recovery: "{Recovery verdict}"
       # one runs[] entry per persona that ran in this trigger
     ```

     **`git_ref` is always `null` for now** — populating it is out of scope for this version.

     **If a persona had zero friction points at Level 2+**, that persona's `friction_points` is simply an empty list — don't invent a placeholder entry.

4. **Move screenshots** — behavior depends on which mode produced this persona's report:
   - **Modes A/B**: if any screenshots exist, create `screenshots/` in the run folder and move every `.ux-report-tmp/shot-{persona-id}-NN.png` file into it, renamed `step-{persona-id}-01.png`, `step-{persona-id}-02.png`, etc. in capture order per persona, then remove the now-empty `.ux-report-tmp/` directory.
   - **Mode C**: captures none — skip this and the `screenshots/` folder entirely.
   - **Mode D**: copy every screenshot in the replayed session-recorder session's `screenshots/` folder into `screenshots/` in this run's folder (the same flat directory Modes A/B use), renaming each file `{persona-id}__{original-filename}` (e.g. `marco__0007.png`, double-underscore separator) — not nested in a subfolder, since the shared render script only looks for images directly inside `screenshots/`, not in subdirectories. Original filenames are preserved as the suffix rather than renumbered to A/B's `step-N` scheme, since no row-to-screenshot mapping is persisted anywhere in the report to renumber accurately against. The persona-id prefix is what prevents collisions when multiple personas replay the same session (session-recorder filenames are bare numeric IDs with no persona information of their own); copy independently per persona — duplicate copies of the same source file, once per persona, are expected, not an error. If a screenshot file listed in the session is missing on disk, skip that one file silently and continue. If the session has no `screenshots/` folder at all, skip this entirely — same reasoning as Mode C. Note: the rendered HTML shows all personas' screenshots in one shared grid (identifiable by the persona-id prefix in each filename), not grouped under each persona's own section — this matches how Modes A/B's screenshots already render today, not a new limitation.

5. **Tell the user the saved path(s) explicitly** — the full resolved destination, whichever root was used, e.g.: "Saved to `<resolved-root>/signals/ux-reports/usability-audit-{timestamp}-{target-slug}/`." Never leave the destination as something to re-derive later.

6. **Ask:** "Want a visual HTML report too?" If the user's trigger phrase already answered this (e.g. "always generate HTML"), don't ask again — just act on what they said.

7. **If yes**, run one `--report` flag per persona report file (label each with the persona's name), omitting `--screenshots-dir` if no screenshots exist:
   The renderer ships with this repo at `skills/report-assets/render-report-html.py`:
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/report-assets/render-report-html.py \
     --template ${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/report-template.html \
     --report "<resolved-root>/signals/ux-reports/{folder}/report-{persona-id}.md:{Persona Name}" \
     --screenshots-dir "<resolved-root>/signals/ux-reports/{folder}/screenshots" \
     --title "{Page Title}" \
     --out "<resolved-root>/signals/ux-reports/{folder}/report.html"
   ```
   substituting one `--report` flag per persona actually run. Then tell the user the full `report.html` path (stating the resolved destination explicitly) and that they can open it with `open <resolved-root>/signals/ux-reports/{folder}/report.html`.

**Failure handling:** if the folder can't be created, a write fails, or the render script exits non-zero, tell the user the report couldn't be saved to disk (or HTML couldn't be generated) and show the error — the report(s) already shown in Step 5 stand regardless; never revise or retract them because of a save failure. If the error mentions the render script or `report-template.html` not being found (e.g. "No such file or directory"), that means the install is incomplete — `skills/report-assets/` should sit alongside `skills/usability-audit/` in the same checkout. Tell the user to update/reinstall from https://github.com/mugenjoka1234/pm-workflow-skills, then retry; the markdown report stands either way.

---

## Step 7 — Done

The saved report from Step 6 is the final artifact. This skill does not upload or record runs anywhere; sharing the report is the user's choice.

---

## Notes for edge cases

**Page won't load / requires auth behind SSO**: Explain to the user that the tool cannot access SSO-protected URLs. Ask them to either use a local dev server or share an unauthenticated URL.

**No persona files found / `personas/` missing**: Tell the user the skill install looks incomplete — the `personas/` directory should sit next to this `SKILL.md` — and stop rather than inventing a persona.

**Page is mostly images / very minimal HTML**: Proceed with what's visible. Note in the report that the analysis is based on visible UI only.

**Very long page**: Capture the full page screenshot but focus the walkthrough on the primary flow, not every element on the page.

**Mode D: 100% agent/test-sourced session**: Refuse — tell the user "This session has no human-driven segments to replay" and suggest Mode A/B live, or check whether the right session was given.

**Mode D: blank or missing `intent`**: Proceed without a pre-filled focus, same as when Mode A gets no focus — don't prompt for one.

**Mode D: session spans multiple distinct jobs**: If the recording clearly covers more than one distinct task, ask which segment to focus on rather than producing one unreadable table for the whole thing.

**Mode D: mid-session viewport change**: Report it as a range/note rather than forcing one fixed viewport value for the whole run.
