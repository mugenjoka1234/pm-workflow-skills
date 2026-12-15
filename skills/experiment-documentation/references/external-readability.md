# External readability — the HTML summary only

Referenced from `SKILL.md`'s Flow 1 and Flow 3/4 checklists. Applies **only to the HTML summary** — never the markdown doc, which is the working source of truth and keeps full technical rigor (exact event names, query details, file paths all belong there).

**The rule:** the HTML summary's prose must be self-contained for a reader **outside the team, with zero context** — someone who has never heard of this ticket, this codebase, or this data warehouse. If a sentence only makes sense to someone already read into the project, it fails.

## What's banned, and what to do instead

| Found | Why it fails | Fix |
|---|---|---|
| An internal platform/tool name, unglossed | Reader doesn't know what it is | Name what it does: "a randomized test", "our analytics data" |
| Warehouse table / query-tool names | Internal plumbing | Cut, or "our analytics data" if sourcing needs a nod |
| A ticket number inline in body prose (e.g. `PROJ-123`) | A ticket number as content | Cut. Ticket links belong only in the sidebar metadata block |
| A feature-flag key name, repeated | Internal naming convention | "a gradual rollout switch" / "a feature toggle" — name what it does |
| Internal filenames a reader can't open ("full breakdown in proposal.md") | Dead reference | Cut, or describe the finding directly |
| Raw code/CSS fragments | Implementation detail | Describe the visible behavior, if it matters |
| Pointers to ad-hoc labels ("Metric B under Decision Metrics") | Reader has to hunt | Name the metric inline wherever it's referenced |
| Unexplained acronyms and team jargon | Zero-context reader | Spell out on first use, or use the plain word |

## The deeper pattern: voice

The list catches literal internal references. The harder, more common failure is **voice**: analyst prose that hedges every clause and stacks caveats inline reads as working notes, not a curated takeaway. Example — accurate and appropriately cautious for the markdown doc:

> "Not yet a causal result. Adoption here is user-chosen, not randomly assigned — users who are already heavier report users are more likely to discover and try a new filter feature regardless of whether the filter itself helps. n=25 adopters is also small enough that a couple of people meaningfully move the rate."

For the HTML summary, the same substance, stated once and plainly: **"Early signal, not proof — the sample is small and adopters may just be more active users to begin with."** State the caveat that actually matters to the decision; cut the layered hedging. Plain does not mean overstated: the honest uncertainty stays, the scaffolding goes.

## Which sections this applies to

- **Applies:** Problem Statement, Hypothesis, Decision Metric(s), Learning, Next Steps — every narrative section. Also the Test Design box's free-text fields (e.g. Methodology) — easy to overlook as "just metadata," but they fail the same way.
- **Does not apply:** the Team/Links sidebar — ticket links, presenter names, and tool references are legitimate metadata there, not narrative prose.

## Referenced by

- `../SKILL.md` — Flow 1 and Flow 3/4 readability-review steps
- `readability-review-prompt.md` — this rule is what the blind reviewer is given verbatim
