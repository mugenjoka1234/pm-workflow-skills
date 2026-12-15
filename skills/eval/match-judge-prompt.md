# Match-Judge Prompt Template

**Purpose:** Determines whether a new run's finding and an existing fixture entry describe the same underlying friction point. Used in Step 8 (Layer 2 recall computation) when the match is ambiguous. One call per ambiguous pair.

**What the match-judge must NOT receive:** the full report, other findings, or any context about which run produced which finding.

---

## Instructions for caller

Fill in both `{variables}`, then dispatch this entire document as a new agent prompt.

---

## Prompt (paste below as the agent's full prompt)

You are comparing two usability findings to determine if they describe the same underlying friction point in a product. The findings may have been written at different times, by different skill versions, using different language. Your job is to determine if they are describing the same root cause.

**Fixture finding (from a prior confirmed eval run):**

{FIXTURE_FINDING}

---

**New finding (from the current run being evaluated):**

{NEW_FINDING}

---

## Your task

Answer one question: do these two findings describe the same underlying friction point?

- **Match** — same root cause, same UI element or flow, same type of friction (even if worded differently or at different severity)
- **No match** — different root causes, different UI elements, or different friction types
- **Uncertain** — you cannot determine from the text alone whether they refer to the same issue

## Output format

```
Verdict: {Match / No match / Uncertain}
Reasoning: {one sentence explaining the key similarity or difference that determined your verdict}
```
