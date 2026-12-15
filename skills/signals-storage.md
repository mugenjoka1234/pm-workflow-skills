# Signals Storage — where artifacts land

Every skill in this set produces files: release notes, metric proposals, readouts, experiment docs, audit reports. This contract decides **which repo root those files are planted under**, so "where did that land?" always has one answer, stated in the completion report, regardless of which directory the session happens to be sitting in.

Skills keep their own relative layout either way — `signals/releases/<release-id>/…`, `signals/experiments/<slug>.*`, `signals/ux-reports/<skill>-{ts}-{slug}/`. This file only decides the root and the write mechanism. Nothing here is hardcoded to any person, account, or organization: the location is the adopting user's choice, recorded in their own config.

Scope: this contract governs every skill that produces output, including the `eval` skill's run files (`signals/eval/…` at the same resolved root; its fixtures are bring-your-own). The tracking plan is the one exception: `signals/tracking-plan.yaml` stays in the target (code) repo, next to the instrumentation it registers.

## The two options

**Option A — separate dedicated signals repo (recommended for multi-repo users).** One repo, under the user's own account (or an org they choose), holding signals across every project they work in. Artifacts stop scattering across whichever repo a session happened to start in, and stay findable from one place. Writes go through the GitHub API — no local clone required (see below).

**Option B — repo-local.** A `signals/` tree inside the project repo the work is about, written with plain local file writes. Simple, self-contained, and the right choice for single-repo use or when artifacts should version alongside the code.

The choice is one setting, applied uniformly across every consuming skill — never decided per-skill, and never inferred silently.

## Config resolution

Resolve in order, **at the point of use, every invocation** — never cache a value read earlier in a long conversation (another session may have changed it):

1. `.claude/ship-to-signal/config.json` relative to the project repo root (project-level override).
2. `~/.claude/ship-to-signal/config.json` (global default).
3. Neither exists → run the first-run bootstrap below.

If a config file exists but fails to parse, treat it as absent and fall through to the next level — but say once, plainly, that the file at that path was found but unreadable, so the user knows a stale/corrupt file exists rather than assuming it was never created.

### Config schema

```json
{ "signalsStorage": "separate-repo", "signalsRepo": "<owner>/<name>", "branch": "main" }
```

```json
{ "signalsStorage": "repo-local" }
```

- `signalsStorage` — `"separate-repo"` or `"repo-local"`. Required.
- `signalsRepo` — `<owner>/<name>` of the user's signals repo. Required for `separate-repo`; the owner is whatever account/org the user chose at setup.
- `branch` — branch artifacts are committed to. Optional, defaults to `"main"`.

This is deliberately a dedicated JSON file, not a section in `CLAUDE.md`: shared prose gets rewritten for unrelated reasons, and a setting embedded there can be silently reworded or dropped as collateral. The config is written by tool calls on the user's behalf, in response to explicit answers — the user is never asked to hand-edit it (though they may, to change the setting later).

## First-run bootstrap

Fires once, the first time any consuming skill needs a destination and no config exists at either level. Ask one question with the choices laid out; the user picks. Nothing is created before they answer.

> Where should ship-to-signal artifacts (release signals, experiment docs, reports) live?
>
> 1. **A separate signals repo** (recommended if you work across multiple repos) — I'll set one up under your account, or point at one you already have.
> 2. **Inside each project repo** — a `signals/` folder alongside the code.

### If they choose a separate repo

Collect three choices, with defaults pre-filled so a single "yes" works:

- **Owner** — default: the user's own GitHub account (resolve via `gh api user --jq .login`). They may name an org instead.
- **Repo name** — suggest `ship-to-signal-data`; they may choose any name.
- **Visibility** — recommend **private** (artifacts contain working notes and metrics); the user chooses.

Then, in order:

1. **Check whether `<owner>/<name>` already exists** (`gh repo view <owner>/<name>`; ignore a not-found error). If it does, **adopt it** rather than creating a second repo — this makes setup idempotent when two sessions bootstrap around the same time, and covers "point at my existing repo" (the user names it, the check confirms it). Say plainly when adopting: "a repo matching that name already exists — using it." If the user named an existing repo that turns out not to exist or not be writable, stop and ask rather than silently creating something else.
2. **Create it if needed, with an initial commit:** `gh repo create <owner>/<name> --private --add-readme` (visibility per the user's choice). `--add-readme` is required, not cosmetic: a repo with zero commits is "empty," and GitHub's Git Data API refuses to create blobs in it (`409 Git Repository is empty`) — the first artifact write would fail. An adopted repo that is somehow empty gets the same treatment: seed it with an initial README commit before writing artifacts.
3. **Optionally seed the folder structure** the skills use, so the repo reads as organized from day one — e.g. `signals/releases/.gitkeep`, `signals/experiments/.gitkeep`, `signals/ux-reports/.gitkeep` — in one commit via `write_commit.py`. Offer it; don't force it. (Skills create paths as needed either way.)
4. **Confirm success before recording anything.** Only after the repo exists (created or adopted) and is writable, write the config to the **global** file (`~/.claude/ship-to-signal/config.json`) — the bootstrap answer is a global default, since the common case is wanting the same behavior everywhere.

### If they choose repo-local

Write `{ "signalsStorage": "repo-local" }` to the global config and proceed. No repo is created, nothing else to set up; skills create `signals/` in the project repo on first write.

### Changing the choice later

A later explicit ask ("for this project, keep signals in the repo" / "switch my signals repo to `<owner>/<name>`") is handled on the spot: write the **project-level** config for a per-project override, or update the global config for a global change, confirming the new destination before the next write. There is no dedicated setup command; the first skill that needs an answer triggers the question, and any later instruction can revise it. Existing artifacts are not migrated automatically — offer to copy them if the user wants, as its own explicit step.

## Writing to a separate repo — API commit, no local clone

Every write to the signals repo — one file, or several that cross-reference each other (an experiment doc's `.md` + `.html` + dashboard landing together) — goes through `skills/signals-storage/write_commit.py`, never a bare API one-liner and never a temporary local clone:

```bash
python3 <skills-dir>/signals-storage/write_commit.py \
  --repo <owner>/<name> --branch main \
  --message "<commit message>" \
  --file <local-path-1>:<repo-path-1> \
  --file <local-path-2>:<repo-path-2>
```

One call is one atomic commit via the GitHub Git Data API (blob → tree → commit → ref update), landing directly on the configured branch — no pull request; a PR per artifact would be review friction on the user's own working notes. The script reuses the `gh` CLI's already-authenticated session, so there is no new credential to manage; it requires `gh` installed and authenticated (`gh auth status`). `--dry-run` prints the call sequence without executing it.

**Why no local clone:** the point of a separate repo is behaving identically whether the session has full filesystem access to sibling repos or is locked to one repo with only API reach — a dev container being the sharpest case. A temporary clone reintroduces exactly that dependency (working git config, push credentials, a container that may not persist). API writes have none of it.

Reading existing artifacts back (state discovery, refreshing a doc) uses the same reach: list/read via `gh api repos/<owner>/<name>/contents/<path>`, or a local clone if the user happens to have one. Never conclude "no artifact exists" from the local filesystem alone when storage is a separate repo.

## The rule every consuming skill follows

**State the resolved destination explicitly in the completion step.** Repo-local: the local path(s). Separate repo: the commit or file URL `write_commit.py` printed. A skill that writes output without saying exactly where it landed has not finished its job.

## Referenced by

- `skills/experiment-documentation/SKILL.md` — before any flow writes; state discovery reads through it too
- `skills/writing-release-notes/SKILL.md` — where the release directory is first decided
- `skills/framing-metrics/`, `skills/measuring-impact/`, `skills/publishing-reports/`, `skills/designing-experiments/` — consume the release directory already resolved upstream; no independent resolution
- `skills/running-ship-to-signal/SKILL.md` — writes nothing, but names which storage mode is active when reporting status
- `skills/usability-audit/SKILL.md`, `skills/announcing-release/SKILL.md`, `skills/eval/SKILL.md` — before saving a report/announcement/eval run
