---
name: eval
description: >
  Evaluates a completed usability audit report against the two-layer eval framework:
  finding-level rubric (Layer 1) + benchmark fixture test (Layer 2).

  Trigger when the user:
  - Says "evaluate report R{N}", "run an eval on...", or "score this report"
  - Asks to assess report quality, validate findings, or check skill improvement
  - Says "update the fixture", "run Layer 1", or "compute F-score"
version: 1.0.1
---

## What this skill does

Scores every finding in a usability audit report on three axes — Accuracy, Persona specificity, Actionability — using input from the prototype builder and a blind agent. Confirmed findings (Real + Actionable) are appended to the benchmark fixture. If a prior fixture exists, Layer 2 metrics (Recall, Precision, F-score) are computed to measure skill version quality.

Output: a structured eval run file under `signals/eval/runs/`, an updated fixture, and a new row
in `signals/eval/version-scores.md` — at the root resolved per
`${CLAUDE_PLUGIN_ROOT}/skills/signals-storage.md` (repo-local under `signals/` in the target repo,
or your separate signals repo under your own account if you've configured one). Resolve that
destination first and state it explicitly; call it `<resolved-root>` below. These eval artifacts
are bring-your-own: no fixture, run history, or version-scores file ships with this repo — the
first run creates them (see Step 0).

---

## Step 0 — Collect input

Ask the user for:
1. **Report** — file path to the HTML report, or run ID (e.g. R3, R9)
2. **Surface** — a short slug naming the surface under test (e.g. `checkout-flow`, `reports-home`); you choose it, and it names that surface's fixture file. Reuse the same slug across runs of the same surface so Layer 2 can compare against prior entries.
3. **Persona** — e.g. Jordan, Rosa, Emeka
4. **Skill version** — check the report footer for the persona version line; if not found, ask

Then check `<resolved-root>/signals/eval/fixtures/{surface}.md` (bring-your-own — create the directory and file, with a `## Active Findings` heading and a `Last updated:` line, if they don't exist yet): does it have any entries under `## Active Findings` (other than the placeholder line)? If yes, Layer 2 applies to this run. Announce: "Fixture has N active entries — Layer 2 (Recall/Precision/F-score) will be computed."

If no active entries (first-pass baseline): announce "No prior fixture entries — this run builds the fixture. Layer 2 will be skipped."

---

## Step 1 — Extract scoreable findings

Open the report and identify every scoreable entry. These are the only entries that get scored:

| Source | What counts |
|---|---|
| PURE friction walkthrough | Rows where Friction = L2 or L3 only |
| Nielsen heuristics | Rows where Score = 1, 2, or 3 only |
| Platform Navigation Signals | Rows where verdict is not the first-listed (ideal) value for that signal in `usability-audit/SKILL.md` Step 4a. The first-listed value for each signal is always the ideal outcome and is never scoreable; every other value is scoreable. Currently: Findability = Partial/Blocked · Data trust = Questioned/Doubted · Context clarity = Uncertain/Lost · Recovery = Effortful/None |

List them in order as Finding 1, Finding 2… Include:
- **Source** (e.g. "PURE L2 Step 6", "Nielsen H2", "Platform Nav — Findability")
- **Finding text** — copy verbatim from the report; do not paraphrase

Announce the count: "Found N scoreable findings."

---

## Step 2 — Builder scoring

Present each finding to the builder one at a time. For each finding show:

```
Finding {N}
Source: {source}
Text: {verbatim finding text}

Score this finding:
  Accuracy:           Real / Disputed / Uncertain
  Persona specificity: Specific / Generic
  Actionability:      Actionable / Vague / Missing
```

After all findings are scored, ask the SUS calibration question:
```
SUS calibration check:
The report shows SUS = {score} ({band}: Poor <50 / Marginal 50–68 / Good 68–80 / Excellent 80+)
Does this band match your assessment of how usable this prototype actually is for {persona}?
  Accurate / Off by one band / Way off
```

---

## Step 3 — Blind agent call

Read `skills/eval/blind-agent-prompt.md` for the exact template.

Gather the inputs:
- **Source code** — path to the surface's component/route files. The report footer or Step 0 should indicate which files were analyzed; read those files. If neither does, ask the builder which files implement the surface.
- **Persona traits** — open `${CLAUDE_PLUGIN_ROOT}/skills/usability-audit/personas/{persona}.md`; extract frontmatter attributes ONLY: `name`, `role`, `tech_ability` (from Attributes section), `price_sensitivity`, `time_investment`, `design_expectation`, `ai_openness`. Do NOT include the JTBD section, narrative body, or any other content.
- **Findings list** — the numbered list from Step 1 (source + verbatim text only; no builder scores)

Fill the template and dispatch one blind agent call for the entire report. Collect its structured response.

---

## Step 4 — Resolve disagreements

Compare the builder's Accuracy verdict (Step 2) against the blind agent's Accuracy verdict (Step 3) for each finding.

For every finding where the verdicts differ, surface to the builder:

```
Finding {N} — Accuracy disagreement
Builder: {verdict}
Blind agent: {verdict} — "{one-sentence reasoning from blind agent}"
Keep your verdict ({builder verdict})? Y / N
```

Builder's choice is final. Record the final Accuracy verdict for each finding.

Also compare Actionability verdicts. Surface disagreements the same way. Builder's choice is final.

---

## Step 5 — Determine confirmed signals

Mark each finding's status:
- **Confirmed signal**: final Accuracy = `Real` AND final Actionability = `Actionable`
- **Not confirmed**: any other combination

Announce: "N of {total} findings confirmed as signals."

---

## Step 6 — Write eval run file

Create `<resolved-root>/signals/eval/runs/{YYYY-MM-DD}-R{N}-{surface}-{persona}-eval.md` (creating the directory if needed) using the template below. Replace all `{placeholders}`.

```markdown
# Eval — R{N} · {Surface} · {Persona} · Skill v{version}

## Metadata
- Run: R{N}
- Surface: {surface}
- Persona: {persona}
- Skill version: v{version}
- Eval date: {YYYY-MM-DD}
- Builder: {builder name}

---

## Findings

### Finding 1
**Source:** {source}
**Finding text:** {verbatim}

| Axis | Builder | Blind agent | Final |
|---|---|---|---|
| Accuracy | {verdict} | {verdict} | {verdict} |
| Persona specificity | {verdict} | — | {verdict} |
| Actionability | {verdict} | {verdict} | {verdict} |

**Status:** {Confirmed signal / Not confirmed — {reason}}

---

[repeat for each finding]

---

## Summary
- Total findings scored: {N}
- Confirmed signals: {N}
- **Signal rate: {N}%**
- Persona-specific findings: {N}
- **Persona differentiation rate: {N}%**
- Blind agent agreement on Accuracy: {N}/{total} ({N}%)
- **SUS calibration: {Accurate / Off by one band / Way off}**

## Layer 2
{If Layer 2 was computed:}
- Recall: {N}%
- Precision: {N}%
- **F-score: {N}%**

{If baseline run (no prior fixture):}
- N/A — baseline run. This run builds the fixture.
```

---

## Step 7 — Update fixture

For each confirmed signal from Step 5:

1. Open `<resolved-root>/signals/eval/fixtures/{surface}.md`
2. Find the current highest ID number (e.g. if last entry is FX-004, next is FX-005; if no entries yet, start at FX-001)
3. Append the entry under `## Active Findings`:

```markdown
### {PREFIX}-{NNN}
- **Persona:** {persona}
- **Source:** {source from Step 1}
- **Finding:** {verbatim finding text}
- **Persona specificity:** {Specific / Generic}
- **Confirmed:** {YYYY-MM-DD} · Run R{N} · Eval file: `runs/{filename}`
- **Skill version:** v{version}
- **Status:** Active
```

4. If the only content under `## Active Findings` is the placeholder line `*(none yet — populated during baseline eval pass)*`, delete that line before appending the first entry.

5. Update `Last updated:` at the top of the fixture file to today's date.

If the surface already has an entry that describes the same friction as a new confirmed signal (same friction, different wording), do not add a duplicate — instead, note in the run file "Finding N matches existing fixture entry {ID}."

---

## Step 8 — Compute Layer 2

**Skip this step if:** the fixture had no active entries before this run (announce "Baseline run — Layer 2 skipped").

**If the fixture had active entries before this run:**

Prior active entries are all entries that existed in the fixture file before Step 7 added new ones. Count them.

For each prior active fixture entry:
- Does any confirmed signal from Step 5 describe the same underlying friction?
- If clearly the same: mark as **covered**
- If clearly different: mark as **not covered**
- If ambiguous: dispatch the match-judge agent using `skills/eval/match-judge-prompt.md` — pass the fixture entry finding text and the new confirmed signal text; the agent returns Match / No match / Uncertain. If Uncertain, ask the builder to decide.

Compute:
```
recall = covered prior fixture entries / total prior active fixture entries
precision = confirmed signals from this run / total findings from this run
F-score = 2 × (precision × recall) / (precision + recall)
```

Round all percentages to the nearest whole number.

Update the `## Layer 2` section of the eval run file (created in Step 6) with these values.

---

## Step 9 — Append to version-scores.md

Append one row to `<resolved-root>/signals/eval/version-scores.md` (create it with a header row matching the columns below if it doesn't exist yet):

| {date} | v{version} | {surface} | R{N} | {signal_rate}% | {persona_diff_rate}% | {ba_agreement}% | {sus_cal} | {recall or —}% | {precision or —}% | {f_score or —}% |

For baseline runs: use `—` for Recall, Precision, and F-score.

Announce: "Eval complete. Signal rate: {N}%. Run file: <resolved-root>/signals/eval/runs/{filename}." — stating the full resolved destination explicitly.
