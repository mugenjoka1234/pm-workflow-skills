# Readability review — blind reviewer dispatch

**Purpose:** blind check of the HTML summary's prose against `external-readability.md`'s rule, run whenever the HTML is created (Flow 1) or updated (Flow 3/4). A fresh reviewer who didn't write the doc catches the internal references and analyst voice the author has gone blind to.

**What the reviewer must NOT receive:** the author's opinion of the doc, any framing suggesting what's wrong or right, the markdown doc, or any other run's results. It receives only the HTML summary's plain-text prose (markup stripped) and the rule itself.

**Dispatch — first available wins, always read-only, findings as text only, never write access to the file:**

1. A fresh subagent/agent session with no shared context with whatever produced the HTML (not a fork of the authoring conversation).
2. Another model CLI the user already has installed, invoked non-interactively in its read-only/plan mode.
3. If neither is available: do a self-review pass against the rule after finishing everything else, and say plainly in the completion report that the review was not blind. Never silently skip the step, and never present a self-review as a blind one.

State in the completion report which path ran. Fix flagged violations and re-run, up to 2 rounds; if not clean after 2, report the remaining violations plainly rather than looping.

**Extracting the prose:** strip `<style>`/`<script>` blocks, embedded image data (`data:image/...;base64,...`), and all tags. Include the narrative sections and Test Design free-text fields; exclude the Team/Links sidebar (out of scope by the rule's own terms).

---

## Prompt (the reviewer's full prompt)

You are checking one document's prose for external readability. You have not seen any other assessment of it and don't know who wrote it. Judge independently.

**The rule you're checking against:**

{EXTERNAL_READABILITY_RULE}
*(Paste the full contents of `external-readability.md`.)*

**The document's prose (markup and embedded images already stripped):**

{HTML_PROSE}
*(Paste the plain-text content of the narrative sections — Problem Statement, Hypothesis, Decision Metrics, Learning, Next Steps — plus Test Design free-text fields. Do not include the Team/Links sidebar.)*

---

## Your task

For each section, check every sentence against the rule. List every violation found, in this exact format — one entry per violation, quoting the exact offending text:

```
Section: {section name}
Offending text: "{exact quote}"
Why it fails: {one sentence, which rule category}
Suggested fix: {a plain-language replacement, or "cut" if it doesn't need to be said at all}
```

If a whole section reads as dense analyst voice (stacked hedges, internal cross-references) rather than one clear stakeholder-facing takeaway, flag the section as a whole with one representative offending sentence, rather than listing every clause separately.

If you find zero violations, write exactly: `CLEAN — no violations found.`

Do not score anything not covered by the rule (grammar, tone preferences beyond what the rule states, formatting). Do not add observations beyond what this task asks for.
