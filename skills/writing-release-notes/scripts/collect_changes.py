#!/usr/bin/env python3
"""Collect commits + budgeted diff excerpts between two git refs for writing-release-notes drafting.

Usage: collect_changes.py --repo PATH --from-ref REF --to-ref REF [--max-diff-chars 60000]
Prints JSON on stdout. Stdlib only, no network.
"""
import argparse, json, re, subprocess, sys
from datetime import datetime

LOW_SIGNAL_RE = re.compile(r"^(chore|ci|build|style)(\(|:)")
HEADER_RE = re.compile(r"([0-9a-f]{40})\x1f(.*?)\x1f(.*?)\x1f(.*?)\x1e", re.DOTALL)
NUMSTAT_RE = re.compile(r"^(\d+|-)\t(\d+|-)\t(.+)$", re.MULTILINE)
TICKET_RE = re.compile(r"\b[A-Z][A-Z0-9]{1,9}-\d+\b")
PER_FILE_CAP = 8000

def is_skipped_path(path):
    name = path.rsplit("/", 1)[-1]
    if name in ("package-lock.json", "yarn.lock") or name.endswith(".lock"):
        return True
    parts = path.split("/")
    return "dist" in parts or "node_modules" in parts

def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout

def parse_commits(raw):
    """Parse `git log --format=%H%x1f%aI%x1f%s%x1f%b%x1e --numstat` output.

    Header records are found by regex (SHA is a unique 40-hex anchor), so the
    numstat lines sitting between one record's \\x1e and the next record's SHA
    never need to be split out by hand.
    """
    matches = list(HEADER_RE.finditer(raw))
    commits = []
    for i, m in enumerate(matches):
        sha, date, subject, body = m.group(1), m.group(2), m.group(3), m.group(4)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        numstat_block = raw[m.end():end]
        files, binary_paths = [], []
        for adds, dels, path in NUMSTAT_RE.findall(numstat_block):
            if adds == "-" or dels == "-":
                binary_paths.append(path)  # binary: no adds/dels, kept out of files/diffing
                continue
            files.append({"path": path, "adds": int(adds), "dels": int(dels)})
        commits.append({"sha": sha, "date": date, "subject": subject.strip("\n"),
                        "body": body.strip("\n"), "files": files,
                        "binary_paths": binary_paths})
    return commits

def build_diff_excerpts(repo, from_ref, to_ref, candidates, max_diff_chars):
    diff_excerpts, skipped_paths, total = [], [], 0
    for i, (path, _churn) in enumerate(candidates):
        diff_text = git(repo, "diff", f"{from_ref}..{to_ref}", "--", path)
        excerpt = diff_text[:PER_FILE_CAP]
        if total + len(excerpt) > max_diff_chars:
            # Budget exhausted: this file and every remaining (lower-churn)
            # candidate are skipped — no best-fit backfill of smaller files.
            skipped_paths.extend(p for p, _ in candidates[i:])
            break
        diff_excerpts.append({"path": path, "chars": len(excerpt), "excerpt": excerpt})
        total += len(excerpt)
    return diff_excerpts, skipped_paths

def extract_tickets(commit):
    """Return the set of Jira-style ticket keys (e.g. PROJ-123) mentioned
    in a commit's subject or body. A commit can carry more than one, as long
    as each is mentioned separately (e.g. "PROJ-100, PROJ-200"). Known
    limitation, not silently mishandled: a hyphenated range shorthand like
    "PROJ-1554-1557" only yields PROJ-1554 -- \\d+ greedily consumes "1554" and the regex has no
    way to know "-1557" is a second key vs. part of the same one without
    guessing at a convention this script can't verify. Ranges like that are
    undercounted, not misgrouped -- the ticket that IS extracted still
    clusters correctly by its own directory/date evidence."""
    return set(TICKET_RE.findall(commit["subject"] + "\n" + commit["body"]))

def _dirname(path):
    return path.rsplit("/", 1)[0] if "/" in path else ""

# Directories almost every ticket touches, regardless of surface -- matching
# on these produces false positives, not real relatedness. In one real
# batch, `public/locales` (every UI-text change) and bare `src`/shared
# hooks directories merged many unrelated features into one oversized
# blob before this filter existed. Checked by leaf segment (the
# last path component), not full path, so a *specific* utils dir nested under
# a real feature (e.g. ".../advanced-filters/utils") is filtered out too --
# an acceptable, minor loss of signal, not a correctness problem, since the
# same ticket almost always also touches a distinctive sibling directory.
_GENERIC_LEAF_DIRS = {
    "locales", "hooks", "types", "constants", "utils", "common", "helpers",
    "assets", "styles", "mocks", "__mocks__", "test", "tests", "__tests__",
}

# Root-level manifest/config files any PR can incidentally touch (adding a
# dependency, a lint rule) regardless of what it's actually about. Popularity
# capping alone doesn't catch these reliably: within any one narrow date
# window a repo-wide file like package.json may happen to be touched by only
# a handful of tickets even though it's not feature-specific to any of
# them -- in one real batch, package.json and a linter config both slipped
# under the cap in a 6-week window and pulled two real feature clusters
# into one still-oversized group before this filter existed.
_GENERIC_FILENAMES = {
    "package.json", "package-lock.json", "yarn.lock", "tsconfig.json",
    ".knip.json", ".eslintrc.json", ".eslintrc.js", ".prettierrc",
}

def _is_meaningful_file(path):
    return path.rsplit("/", 1)[-1] not in _GENERIC_FILENAMES

def _is_meaningful_dir(d):
    """A directory counts as surface evidence only if it's specific enough
    to mean something: at least two path segments (excludes a bare
    single-segment root like `src`) and not a known generic/shared leaf name."""
    if not d:
        return False
    segments = d.split("/")
    if len(segments) < 2:
        return False
    return segments[-1].lower() not in _GENERIC_LEAF_DIRS

def build_ticket_clusters(commits):
    """Group commits by ticket key -- one entry per distinct key, each with
    its commit shas, date range, the set of directories it touched (filtered
    by _is_meaningful_dir), and the set of exact file paths it touched
    (skipped paths excluded either way, same rule as churn). Commits with no
    ticket key are not clustered here; they stay in the plain `commits` list,
    same as before this pass existed -- a known limitation, not silently
    hidden (a real launch commit for a new feature may carry no ticket
    number in its subject at all)."""
    raw = {}
    for c in commits:
        tickets = extract_tickets(c)
        if not tickets:
            continue
        dt = datetime.fromisoformat(c["date"])
        all_files = {f["path"] for f in c["files"] if not is_skipped_path(f["path"])}
        dirs = {d for d in (_dirname(p) for p in all_files) if _is_meaningful_dir(d)}
        files = {p for p in all_files if _is_meaningful_file(p)}
        for t in tickets:
            entry = raw.setdefault(t, {"shas": [], "dates": [], "dirs": set(), "files": set()})
            entry["shas"].append(c["sha"])
            entry["dates"].append(dt)
            entry["dirs"] |= dirs
            entry["files"] |= files
    clusters = {}
    for t, e in raw.items():
        clusters[t] = {
            "shas": e["shas"],
            "start": min(e["dates"]),
            "end": max(e["dates"]),
            "dirs": e["dirs"],
            "files": e["files"],
        }
    return clusters

def _range_gap_days(a, b):
    """Days between two clusters' [start, end] date ranges. 0 if they overlap."""
    if a["end"] >= b["start"] and b["end"] >= a["start"]:
        return 0
    return max(a["start"] - b["end"], b["start"] - a["end"]).days

def _surface_popularity(clusters, key):
    """How many distinct tickets touch each dir/file (key = 'dirs' or 'files').
    A directory or file touched by most of the tickets in this batch is
    structural to the codebase, not evidence two specific tickets are the
    same story -- in one real run, a single shared component directory
    (where many unrelated features' files all happen to live directly) was
    touched by most tickets in the batch and merged everything into one
    oversized blob before this popularity cap existed. Computed fresh per invocation, not
    hardcoded, so it adapts to whatever a given repo's own structure is."""
    pop = {}
    for c in clusters.values():
        for p in c[key]:
            pop[p] = pop.get(p, 0) + 1
    return pop

def find_followon_groups(clusters, day_window=30, max_surface_popularity=5):
    """Connected components over ticket-clusters that share >=1 touched
    file or directory -- capped to surfaces touched by at most
    max_surface_popularity tickets in this batch, so a repo-wide shared
    component directory can't silently merge unrelated tickets -- within
    day_window days of each other. A hint for the drafting step to check,
    never an automatic merge -- see writing-release-notes SKILL.md step 2.
    Connected components (not just adjacent pairs) so a staggered chain
    links end to end even though the first and last ticket alone are well
    outside the window."""
    tickets = sorted(clusters.keys())
    dir_pop = _surface_popularity(clusters, "dirs")
    file_pop = _surface_popularity(clusters, "files")
    parent = {t: t for t in tickets}

    def find(t):
        while parent[t] != t:
            t = parent[t]
        return t

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    edges = []
    for i, a in enumerate(tickets):
        for b in tickets[i + 1:]:
            shared_dirs = {d for d in clusters[a]["dirs"] & clusters[b]["dirs"]
                            if dir_pop[d] <= max_surface_popularity}
            shared_files = {f for f in clusters[a]["files"] & clusters[b]["files"]
                             if file_pop[f] <= max_surface_popularity}
            if not shared_dirs and not shared_files:
                continue
            if _range_gap_days(clusters[a], clusters[b]) <= day_window:
                edges.append((a, b, shared_dirs, shared_files))
                union(a, b)

    members_by_root = {}
    for t in tickets:
        members_by_root.setdefault(find(t), []).append(t)

    groups = []
    for members in members_by_root.values():
        if len(members) < 2:
            continue
        member_set = set(members)
        group_edges = [e for e in edges if e[0] in member_set and e[1] in member_set]
        shared_dirs = sorted({d for e in group_edges for d in e[2]})
        shared_files = sorted({f for e in group_edges for f in e[3]})
        bits = []
        if shared_dirs:
            bits.append(f"director{'y' if len(shared_dirs) == 1 else 'ies'}")
        if shared_files:
            bits.append(f"file{'s' if len(shared_files) != 1 else ''}")
        groups.append({
            "tickets": sorted(members),
            "shared_dirs": shared_dirs,
            "shared_files": shared_files,
            "reason": f"shared {' and '.join(bits)} (each touched by <= {max_surface_popularity} "
                      f"tickets in this batch), staggered within {day_window}d of each other",
        })
    return groups

def _serialize_clusters(clusters):
    return {
        t: {"shas": c["shas"], "date_range": {"start": c["start"].isoformat(), "end": c["end"].isoformat()},
            "dirs": sorted(c["dirs"]), "files": sorted(c["files"])}
        for t, c in clusters.items()
    }

def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--from-ref", required=True)
    ap.add_argument("--to-ref", required=True)
    ap.add_argument("--max-diff-chars", type=int, default=60000)
    ap.add_argument("--followon-days", type=int, default=30,
                    help="Ticket-clusters sharing a touched directory/file within this many days "
                         "of each other are flagged as a possible single release story.")
    ap.add_argument("--max-surface-popularity", type=int, default=5,
                    help="A shared directory/file counts as evidence only if at most this many "
                         "tickets in the batch touch it -- caps out repo-wide shared components.")
    args = ap.parse_args(argv)

    raw = git(args.repo, "log",
              "--format=%H%x1f%aI%x1f%s%x1f%b%x1e", "--numstat",
              f"{args.from_ref}..{args.to_ref}")
    all_commits = parse_commits(raw)

    dates = [c["date"] for c in all_commits]
    window = {"start": min(dates) if dates else None, "end": max(dates) if dates else None}

    commits, low_signal = [], []
    churn = {}       # path -> total adds+dels across kept commits
    skipped_paths = set()
    for c in all_commits:
        if LOW_SIGNAL_RE.match(c["subject"]):
            low_signal.append({"sha": c["sha"], "subject": c["subject"]})
            continue
        binary_paths = c.pop("binary_paths")
        commits.append(c)
        skipped_paths.update(binary_paths)
        for f in c["files"]:
            if is_skipped_path(f["path"]):
                skipped_paths.add(f["path"])
                continue
            churn[f["path"]] = churn.get(f["path"], 0) + f["adds"] + f["dels"]

    candidates = sorted(churn.items(), key=lambda kv: (-kv[1], kv[0]))
    diff_excerpts, budget_skipped = build_diff_excerpts(
        args.repo, args.from_ref, args.to_ref, candidates, args.max_diff_chars)
    skipped_paths.update(budget_skipped)

    ticket_clusters = build_ticket_clusters(commits)
    possible_release_groups = find_followon_groups(
        ticket_clusters, args.followon_days, args.max_surface_popularity)

    out = {
        "from_ref": args.from_ref,
        "to_ref": args.to_ref,
        "window": window,
        "commits": commits,
        "diff_excerpts": diff_excerpts,
        "ticket_clusters": _serialize_clusters(ticket_clusters),
        "possible_release_groups": possible_release_groups,
        "excluded": {
            "low_signal_commits": low_signal,
            "skipped_paths": sorted(skipped_paths),
        },
    }
    print(json.dumps(out, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
