# Interaction Standards Reference

**ref-version:** 1.0.0  
**last-updated:** 2026-07-15  
**Maintained by:** pm-workflow-skills contributors  
**To update:** Submit a PR to `mugenjoka1234/pm-workflow-skills` editing only this file. Bump `ref-version` and `last-updated` with every change.

---

## Buttons

- Only ONE primary action per screen or container; multiple primaries dilute hierarchy.
- Left-aligned (F-pattern) by default; right-aligned (Z-pattern) in modals/wizards for forward progress.
- Don't use buttons for navigation; use links for page changes.
- Labels: concise, action-oriented, title case, verb-noun (max 3 words).

---

## Modals and Overlays

- Never nest modals. Update content within the same modal if needed.
- Modals must follow explicit user action; never appear automatically on load.
- Limit to one primary + one secondary/tertiary action.
- On mobile: use bottom sheets (not modals) for most scenarios.

---

## Forms and Inputs

- Validate on blur/field completion; show contextual errors via built-in messages.
- Don't put critical info in placeholders (they disappear on focus).
- Don't mix floating and non-floating labels in the same form.
- Size inputs to expected value length.

---

## Navigation and Tabs

- Tabs: concise labels, limited count for readability; don't use for primary/global navigation.
- Only one search input per page/scope; place at top of search context.

---

## Tables

- Right-align numbers for comparison; left-align other content.
- Don't mix densities or cell types within a column.
- Column headers in Title Case; keep brief to avoid wrapping.

---

## Alerts and Feedback

- Use alerts sparingly; one CTA per alert; dismiss when no longer relevant.
- Growl notifications: use timeout for non-critical, persistent for critical/actionable.

---

## Empty States

- Must include a headline + body + CTA. Use constructive, neutral tone.
- Prefer secondary CTA when a primary action already exists on screen.

---

## Cards

- Keep content concise; avoid overcrowding.
- Selectable cards: use consistent selection patterns (checkbox, radio, button).

---

## Spacing (layout system)

- XL space: between major content sections, around canvas edges, between columns.
- LG space: card padding, separating media from content within cards.
- MD space: between form fields, between cards in a grid, general-purpose gaps.
- SM space: between closely related items (button groups, icon + label, paragraphs).

---

## Icons

- Always pair icons with text labels for less-experienced users.
- Use Icon Button for actions to meet touch-target sizes.
