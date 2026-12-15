# HTML summary template — structure, screenshots, Gantt, lightbox

Referenced from `SKILL.md`'s Flow 1/3/4 wherever the HTML summary is produced or updated. Generate the file from `../template.html` — replace the `{{PLACEHOLDERS}}` with actual experiment content, keep the structure and classes as they are. The template is fully self-contained (system fonts, inline CSS/JS, no external requests) so the file still renders years later from the repo alone. Keep it that way: no web fonts, no CDN scripts, no remote images — embed screenshots as data URIs or reference files that travel with the doc.

**Layout:** 3-column CSS grid (minmax floors, not bare `1fr` — a wide screenshot otherwise steals width from the text columns), 2 rows.

**Left column (spans both rows):**

- **Header box** — neutral slate by default (pre-results). Outcome is set by class, never inline color: `state-win` (green), `state-loss` (red), `state-inconclusive` (gray). Contents: team line (small, uppercase, contenteditable); outcome title — "W/L/I for [topic] - roll out/back" pre-results, resolved title + optional `⚠️ Caveat` after (see `results-update.md`); experiment name (large).
- **Control box** — header "Control", then description / screenshots / mini-Gantt as applicable (composition rules below). Screenshot `<img>` tags use `class="screenshot"` **alone, no inline `style`** — an inline width/height has higher specificity than the class, silently overrides its sizing, and lets the image render at native pixel width, blowing out the grid.
- **Treatment box(es)** — same presentation as Control. Single treatment: one box. Two treatments (A/B/C): `.treatments-container` with two separate `.treatment-box` elements headed "Treatment A" / "Treatment B" — **never both treatments in one combined box**. **Never duplicate an image to fill space** — show only images that exist.
- **Team/links box** — presenter/analyst/engineer/designer (contenteditable); issue-tracker and experiment-platform links as clickable `<a target="_blank" rel="noopener">`, **not contenteditable**. This sidebar is metadata, exempt from the external-readability rule.

**Center column:** Problem Statement and Hypothesis sections, each with a title and accent bar; hypothesis as a highlighted box with a bulleted list; `<span class="highlight">` for key metrics.

**Right column:** Test Design box — Experiment Type, Test Period, Sample Size, Target Audience, Methodology, all contenteditable.

**Bottom section (spans center+right):** Decision Metric(s), Learning, Next Steps. Learning carries "Key informative metrics: …" pre-results and real findings after; Next Steps blank at Flow 1 creation unless a real step is already known, filled in Flow 3/4.

**Corner controls:** a Save button (fixed top-right) that downloads the edited HTML via the Blob API under `{{FILENAME}}`; it highlights when there are unsaved edits, and `beforeunload` warns before losing them. All narrative text is contenteditable; links are not.

## Control/treatment presentation — compose from what's true

Description, screenshots, and a mini-Gantt **stack** — they are not alternatives. Never drop real screenshots because a Gantt exists, and never skip a Gantt that adds information because screenshots exist.

1. **Screenshots** (`<img class="screenshot">`) — always include when they exist: a captured UI change, a walkthrough frame, a user-provided pre/post comparison. Nothing crowds this out.
2. **Mini-Gantt** (`.mini-gantt` classes in the template) — additive. Add when the change is fundamentally about a *sequence or parallelism of steps* (e.g. screenshot of the finished UI plus a Gantt showing how much faster the steps behind it now run).
3. **Plain text** (`.control-text` / `.treatment-text`) — fallback only when there's neither a screenshot nor a sequence story.

**Screenshots need click-to-zoom, always.** The layout keeps thumbnails small so three columns of text stay legible; that tradeoff only holds if full resolution is one click away. The template wires this in (overlay, `cursor: zoom-in`, click to open, Escape/click to close) — keep it, and if hand-building HTML outside the template, port that block rather than skipping it.

**Authoring a mini-Gantt:**

- State the scale in a comment above the block (e.g. `<!-- 8-week scale; each 12.5% = 1 week -->`); every `left`/`width` is a percentage against it. Do the arithmetic; don't eyeball positions.
- One `.gantt-track` = one lane. Multiple bars in one track at increasing `left` = sequential steps. Tracks starting at the same `left` = parallel work.
- Bar colors are semantic, reused consistently: `bar-warn` (manual/inefficient step), `bar-build` (build/fix), `bar-qa` (validation), `bar-plan` (planning/research/design), `bar-good` (positive/efficient step), `bar-fade` (decaying activity). `.gantt-marker` is a point-in-time label; `.gantt-annotation` (`.warn`/`.good`) is a free-floating note.
- Close with a `.gantt-total` line (`.bad` or `.good`) summarizing the takeaway in one line. Don't skip it.
- **Gantt only when there's a real sequence/parallelism story** — never as generic visual interest.

## Optional components — content-gated, never default

The template's CSS includes two component families absent from its default skeleton. Use either only when the doc's subject matter genuinely matches; adding them "for polish" is exactly what makes them stop meaning anything.

- **Issue chips** (`.issue-chips`, `.ichip-defect`/`-gap`/`-ux`/`-impl`) — only when the analysis uses a categorized-issue taxonomy the user actually named. Don't invent a taxonomy to justify chips.
- **`.phase2-stub`** — only for a literal, named next phase of the *same* feature worth previewing inline. A generic "future work" note belongs in Next Steps as plain text.

## Placeholders

`{{TEAM_NAME}}`, `{{EXPERIMENT_NAME}}`, `{{HEADER_STATE_CLASS}}` (empty pre-results, else `state-win`/`state-loss`/`state-inconclusive`), `{{OUTCOME_TITLE}}`, `{{CAVEAT}}` (empty, or `⚠️ Caveat`), `{{CONTROL_DESCRIPTION}}`, `{{TREATMENT_DESCRIPTION}}`, `{{CONTROL_IMAGE}}`, `{{TREATMENT_IMAGE}}`, `{{PRESENTER}}`, `{{ANALYST}}`, `{{ENGINEER}}`, `{{DESIGNER}}`, `{{ISSUE_LINKS}}`, `{{EXPERIMENT_URL}}`, `{{PROBLEM_STATEMENT}}`, `{{HYPOTHESIS_BULLETS}}`, `{{EXPERIMENT_TYPE}}`, `{{TEST_PERIOD}}`, `{{SAMPLE_SIZE}}`, `{{TARGET_AUDIENCE}}`, `{{METHODOLOGY}}`, `{{DECISION_METRICS}}`, `{{LEARNING}}`, `{{NEXT_STEPS}}`, `{{FILENAME}}`.

Rules for filling them:

- `{{EXPERIMENT_URL}}` lands in an `href`: fill only with an `https://` URL; if none exists, remove the link rather than inserting another scheme or a placeholder.
- `{{FILENAME}}` is this file's own basename (e.g. `checkout-one-step-signup.html`) — the Save button downloads under that name. It must be the real name at the real resolved destination (see `../../signals-storage.md`), never a scratch path. If the destination genuinely isn't decided yet, resolve it before generating — don't fill in a plausible-looking path nobody will find the file at.
- No placeholder may survive into the finished file. An unfilled `{{...}}` is a defect; genuinely unknown content becomes a named gap in the markdown doc and plain "TBD — <what's missing>" text here.
