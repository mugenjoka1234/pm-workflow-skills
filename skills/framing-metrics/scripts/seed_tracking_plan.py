#!/usr/bin/env python3
import re
import sys
import os
from pathlib import Path
from collections import defaultdict

def scan_repo(repo_path):
    """Scan repo for tracking events. Returns {event: [sorted paths]}."""
    repo = Path(repo_path).resolve()
    skip_dirs = {"node_modules", ".git", "dist", ".build"}
    extensions = {".js", ".ts", ".jsx", ".tsx", ".py", ".swift", ".kt", ".java"}
    pattern = re.compile(
        r"(?:\btrack|\bcapture|\blogEvent|analytics\.\w+)\(\s*['\"]([A-Za-z0-9_.]+)['\"]"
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
                event_name = match.group(1)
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

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] != "--repo":
        print("Usage: seed_tracking_plan.py --repo PATH", file=sys.stderr)
        sys.exit(1)

    repo_path = sys.argv[2]
    events = scan_repo(repo_path)
    yaml = emit_yaml(repo_path, events)
    print(yaml)
