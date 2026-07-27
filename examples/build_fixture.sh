#!/bin/bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/.build/demo-app"
STAGES="$HERE/fixture-stages"
rm -rf "$APP"; mkdir -p "$APP"
cd "$APP"
git init -q -b main
git config user.name "Demo Dev"; git config user.email "demo@example.com"

commit_stage() {  # $1=stage dir  $2=message  $3=date
  cp -R "$STAGES/$1/." "$APP/"
  git add -A
  GIT_AUTHOR_DATE="$3" GIT_COMMITTER_DATE="$3" git commit -q -m "$2"
}

commit_stage 00-baseline        "feat: initial brewlog app"                 "2026-05-01T09:00:00 +0000"
git tag v0.1.0
commit_stage 01-tasting-notes   "feat: add tasting notes to brew log"       "2026-07-01T10:00:00 +0000"
commit_stage 02-one-step-signup "feat: collapse signup to a single step"    "2026-07-01T11:00:00 +0000"
commit_stage 03-fix-brew-dupes  "fix: dedupe brew timer log entries"        "2026-07-01T12:00:00 +0000"
commit_stage 04-chore-deps      "chore: bump build tooling"                 "2026-07-01T13:00:00 +0000"
commit_stage 05-digest-optin    "feat: add weekly digest opt-in"            "2026-07-01T14:00:00 +0000"
git tag v0.2.0
echo "fixture ready: $APP  ($(git rev-list --count HEAD) commits, tags: $(git tag | tr '\n' ' '))"
