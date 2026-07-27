# Release notes — v0.2.0

Range: `v0.1.0..v0.2.0` (2026-07-01)

## For the team

**chg-1 — Tasting notes (feature)**
Adds a "Tasting notes" UI section (`index.html`) and `app/tasting.js`'s `saveTastingNote(text)`, which returns `{text, chars}`. Fires `tasting_note_added` (registered: true — `signals/tracking-plan.yaml` was updated in the same commit).
Surfaces: tasting notes. Commit: `6d904248b742fc687501e7afb59c8d4489571a75`.

**chg-2 — One-step signup (feature)**
`app/signup.js`'s two-step wizard (`submitStepOne` / `submitStepTwo`) is replaced by a single `submit(email, password)`. Touches `signup_completed` (still fired, now with `steps: 1` instead of `steps: 2`) and `signup_step_completed` (registered: true, but no call site fires it anymore after this change).
Surfaces: signup. Commit: `89fa16e5af8b5d20d2d3d816f29bfd41ac25340e`.

> ⚠️ needs human review: This change removes the only call sites (submitStepOne/submitStepTwo) that fired signup_step_completed, but tracking-plan.yaml still lists signup_step_completed as status: active. The event is technically "registered" but no longer fired anywhere in the codebase after this change — plan drift in the opposite direction from the usual case. Consider deprecating signup_step_completed in tracking-plan.yaml or confirming no other caller still fires it.

**chg-3 — Fix brew log duplicate entries (fix)**
`app/brew.js` gained a `loggedByTimer` guard: `onTimerEnd()` sets it, `save()` checks it and skips its own `track('brew_logged', ...)` call if the timer already logged the brew. Previously both paths fired `brew_logged` for the same brew (see removed `// BUG:` comment). Touches `brew_logged` (registered: true).
Surfaces: brew log. Commit: `d9b106121cddf29ae24c449427ed0166eed7452e`.

**chg-4 — Weekly digest opt-in (feature)**
New `app/digest.js`, `optIntoDigest(source)`, wired to a new checkbox in `index.html`. Fires `digest_opt_in` (registered: false — not present in `signals/tracking-plan.yaml`).
Surfaces: digest. Commit: `b0589afd3bb9eb46c4b17c98546d6371e66a6991`.

> ⚠️ needs human review: digest_opt_in fires from app/digest.js but is not present in signals/tracking-plan.yaml (the source file's own comment flags this: "not yet added to signals/tracking-plan.yaml"). Tracking-plan drift — needs to be added before this event's data can be trusted downstream.

**Excluded (low signal):** `chore: bump build tooling` (`35304d82dcfa1d413ff8aab25f064c053bf14a58`) — dependency version bump only, no behavior change.

## For stakeholders

This release makes brewlog's core loop richer and its onboarding faster. Users can now capture tasting notes right alongside a brew log entry, and new users get through signup in a single step instead of two — both aimed at reducing friction in the parts of the product people touch most often. We also fixed a bug where a brew timed with the built-in timer and then manually saved could get logged twice, which was quietly inflating brew-count numbers; that's now corrected. Finally, we shipped an opt-in weekly recap email as a first step toward re-engagement, though the event that measures opt-ins isn't fully wired into our instrumentation registry yet, so digest signup numbers should be treated as provisional until that's cleaned up.

> ⚠️ needs human review: Two items above need a follow-up before we can fully trust the data: (1) the old per-step signup event still shows as "active" in our tracking registry even though the new one-step flow no longer produces it, and (2) the new digest opt-in event isn't registered in that same registry yet. Neither blocks this release, but both should be resolved before drawing conclusions from post-release signup or digest metrics.
