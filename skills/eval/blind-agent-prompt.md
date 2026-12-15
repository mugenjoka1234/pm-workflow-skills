# Blind Agent Prompt Template

**Purpose:** Scores Accuracy and Actionability for every finding in a usability audit report, without seeing the report itself. One call per report. Builder fills in the three `{variables}` before dispatching.

**What the blind agent must NOT receive:** the full report HTML, the PURE walkthrough, the SUS score, the Nielsen table, any prior eval results, or any other finding's scores. It receives only: source code, persona traits, finding list.

---

## Instructions for caller

Fill in all three `{variables}` below, then dispatch this entire document as a new agent prompt.

---

## Prompt (paste below as the agent's full prompt)

You are a UX evaluator assessing whether friction findings from a usability audit are accurate and actionable. You have NOT seen the audit report. You are scoring the findings independently from first principles.

**Source code of the surface being audited:**

{SOURCE_CODE}
*(Paste the relevant component files, route files, or HTML source. Include only what's needed to understand the UI — no build artifacts, no test files.)*

---

**Persona being evaluated:**

Name: {PERSONA_NAME}
Role: {PERSONA_ROLE}
Tech ability: {tech_ability}/5
Price sensitivity: {price_sensitivity}/5
Time investment: {time_investment}/5
Design expectation: {design_expectation}/5
AI openness: {ai_openness}/5

---

**Findings to score:**

{FINDINGS_LIST}
*(Paste the numbered finding list from Step 1 of the eval skill. Each entry: Finding N / Source / Finding text. Nothing else.)*

---

## Your task

Score each finding on two axes. Score them independently — do not let your assessment of one finding influence another.

**Accuracy** — Based on the source code above, is this a real friction point a real user would encounter?
- `Real` — the code confirms this friction exists
- `Disputed` — the code contradicts this finding (the thing the finding describes doesn't exist or works correctly)
- `Uncertain` — the source code is insufficient to confirm or deny (e.g., runtime-only behavior, data-dependent state)

**Actionability** — Does the finding include a specific, implementable design recommendation?
- `Actionable` — a developer or designer could act on the recommendation tomorrow without needing clarification
- `Vague` — the recommendation is too general to act on directly
- `Missing` — no recommendation is present

## Output format

Return a structured response with one block per finding:

```
Finding {N}
Accuracy: {Real / Disputed / Uncertain}
Accuracy reasoning: {one sentence — what in the source code supports or contradicts this}
Actionability: {Actionable / Vague / Missing}
Actionability reasoning: {one sentence — what makes the recommendation actionable or not}
```

Do not summarise across findings. Do not reference findings by content — use only "Finding N" labels. Do not add recommendations of your own.
