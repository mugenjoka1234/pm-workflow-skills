#!/usr/bin/env python3
import re
import sys
import os
from pathlib import Path
from collections import defaultdict

def scan_repo(repo_path):
    """Scan repo for tracking events. Returns {event: [sorted paths]}."""
    repo = Path(repo_path).resolve()
    # "hars" excludes recorded network-capture fixtures (e.g. playwright/hars/) --
    # found in a real codebase: a minified third-party marketing-pixel
    # library bundled in one such recording produced a coincidental "event: SOME_
    # SNAKE_CASE_LOOKING_THING" match with no relation to this app's own tracking.
    # ".node-modules" is a pre-existing gap, not one this pass introduced: a
    # devcontainer convention (e.g. .devcontainer/.node-modules/) that
    # the plain "node_modules" exact-match below never covered, so vendored test
    # fixtures three levels of dependency deep were always being scanned as if
    # they were this app's own source. Vendored/captured payloads are never real
    # application source, same category as node_modules/dist/.build.
    skip_dirs = {"node_modules", ".node-modules", ".git", "dist", ".build", "hars"}
    extensions = {".js", ".ts", ".jsx", ".tsx", ".py", ".swift", ".kt", ".java"}
    # Two argument shapes: a quoted string literal ('reports_page.click'), or an
    # enum/const-style reference (UserEvents.DATE_RANGE_CLICK, or a bare
    # DATE_RANGE_CLICK) -- a common calling convention
    # (EventTracker.track(UserEvents.X, ...)), which
    # the string-only pattern silently missed on every single call site, reporting
    # spurious drift for every enum-referenced event in that codebase. The enum
    # reference must contain an underscore (SCREAMING_SNAKE_CASE, true of every
    # real example found so far) -- without that floor, a bare [A-Z][A-Z0-9_]*
    # also matches single/double-letter identifiers inside minified vendor JS
    # (found scanning recorded network-capture fixtures: junk matches
    # like a lone "A" or "E"), which a real event name is never shaped like. The
    # enum branch only supports one dotted namespace segment (Namespace.CONST),
    # not arbitrary nesting -- real enough for the confirmed use case, not
    # engineered past it. Two more real conventions seen in the wild:
    # found: `trackEvent: UserEvents.X` and `dataEid: UserEvents.X`, both plain
    # object-literal properties, not function calls at all -- same enum-reference
    # shape, different syntax, and different property names from each other.
    # Rather than hardcode each literal property name as its own alternative
    # (a losing game against however many more conventions the next codebase
    # uses), this branch matches any property name that reads as tracking-related
    # (contains "track", "event", or "eid", case-insensitive) followed by an
    # enum-shaped value -- the SCREAMING_SNAKE_CASE argument requirement already
    # does most of the real filtering, so a loosely-named property is an
    # acceptable, still-reviewed candidate rather than a silent miss. Like the
    # string case, every match here is still just a candidate: real events land
    # as status: proposed and need human review either way.
    pattern = re.compile(
        r"(?:"
        r"(?:\btrack|\bcapture|\blogEvent|analytics\.\w+)\("
        r"\s*(?:"
        r"['\"]([A-Za-z0-9_.]+)['\"]"
        r"|(?:[A-Za-z_]\w*\.)?([A-Z][A-Z0-9]*_[A-Z0-9_]*)\b"
        r")"
        r"|"
        r"\b[A-Za-z]*(?:[Tt]rack|[Ee]vent|[Ee]id)[A-Za-z]*\s*:\s*(?:[A-Za-z_]\w*\.)?([A-Z][A-Z0-9]*_[A-Z0-9_]*)\b"
        r")"
    )

    events = defaultdict(set)

    for root, dirs, files in os.walk(repo):
        # Filter out skip_dirs in-place (modifies dirs for next iteration)
        dirs[:] = [d for d in dirs if d not in skip_dirs]

        for file in files:
            if Path(file).suffix not in extensions:
                continue
            filepath = Path(root) / file
            try:
                content = filepath.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            # Find all matches
            for match in pattern.finditer(content):
                event_name = match.group(1) or match.group(2) or match.group(3)
                # Store relative path
                rel_path = filepath.relative_to(repo).as_posix()
                events[event_name].add(rel_path)

    return events

def _escape_yaml_string(s):
    """Escape a string for YAML: quote and escape embedded quotes and backslashes."""
    escaped = s.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'

def emit_yaml(repo_path, events):
    """Emit tracking-plan YAML."""
    repo = Path(repo_path).resolve()
    project_name = repo.name

    yaml_lines = [
        "# Generated tracking-plan starter.",
        "# Review each event's status, fill in properties if needed.",
        "spec_version: 1",
        f"project: {_escape_yaml_string(project_name)}",
        "events:",
    ]

    # Sort events by name
    for event in sorted(events.keys()):
        paths = sorted(events[event])
        yaml_lines.append(f"  - name: {_escape_yaml_string(event)}")
        yaml_lines.append("    status: proposed")
        yaml_lines.append("    triggers:")
        for path in paths:
            yaml_lines.append(f"      - {_escape_yaml_string(path)}")
        yaml_lines.append("    properties: []")

    return "\n".join(yaml_lines)

def _strip_line_suffix(trigger_path):
    """Strip an optional trailing ':NNN' line number. A colon not followed
    solely by digits (e.g. a literal ':' in a directory name) is left alone."""
    return re.sub(r":\d+$", "", trigger_path)

def verify_plan(repo_path, plan_path):
    """Compare an existing tracking-plan.yaml against a fresh source scan.

    Returns (drifted, unregistered):
      drifted = [(event_name, status, [missing trigger paths])] for events whose
                 registered triggers no longer have a matching call site
      unregistered = sorted [event_name, ...] found in code but absent from the plan
    """
    import yaml as _yaml  # local import: only needed for --verify, keeps --seed dependency-free

    plan = _yaml.safe_load(Path(plan_path).read_text()) or {}
    scanned = scan_repo(repo_path)

    drifted = []
    known_names = set()
    for event in plan.get("events") or []:
        name = event.get("name")
        if name is None:
            continue
        known_names.add(name)
        registered = {_strip_line_suffix(t) for t in event.get("triggers", [])}
        actual = scanned.get(name, set())
        missing = sorted(registered - actual)
        if missing:
            drifted.append((name, event.get("status", "unknown"), missing))

    unregistered = sorted(set(scanned.keys()) - known_names)
    return drifted, unregistered

def print_verify_report(drifted, unregistered):
    if not drifted and not unregistered:
        print("No drift found — every registered event's triggers still match, no new unregistered calls.")
        return
    if drifted:
        print(f"Drift found — {len(drifted)} registered event(s) with a trigger that no longer matches any call site:")
        for name, status, missing in drifted:
            print(f"  - {name} (status: {status}):")
            for path in missing:
                print(f"      no longer found at: {path}")
        note = "Consider whether status should move to 'deprecated' (or the trigger path needs updating) — never assume which without checking."
        print(f"    {note}")
    if unregistered:
        print(f"{len(unregistered)} event(s) found in code but not in tracking-plan.yaml:")
        for name in unregistered:
            print(f"  - {name}")
        print("    Add these with status: proposed and review before treating as active.")

if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "--verify" and sys.argv[2] == "--repo" and sys.argv[4] == "--plan":
        drifted, unregistered = verify_plan(sys.argv[3], sys.argv[5])
        print_verify_report(drifted, unregistered)
        sys.exit(1 if (drifted or unregistered) else 0)
    elif len(sys.argv) >= 3 and sys.argv[1] == "--repo":
        events = scan_repo(sys.argv[2])
        print(emit_yaml(sys.argv[2], events))
    else:
        print("Usage:\n  seed_tracking_plan.py --repo PATH                  (seed a new starter plan)\n  seed_tracking_plan.py --verify --repo PATH --plan PATH  (check an existing plan for drift)", file=sys.stderr)
        sys.exit(1)
