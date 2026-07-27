#!/usr/bin/env python3
"""Collect commits + budgeted diff excerpts between two git refs for writing-release-notes drafting.

Usage: collect_changes.py --repo PATH --from-ref REF --to-ref REF [--max-diff-chars 60000]
Prints JSON on stdout. Stdlib only, no network.
"""
import argparse, json, re, subprocess, sys

LOW_SIGNAL_RE = re.compile(r"^(chore|ci|build|style)(\(|:)")
HEADER_RE = re.compile(r"([0-9a-f]{40})\x1f(.*?)\x1f(.*?)\x1f(.*?)\x1e", re.DOTALL)
NUMSTAT_RE = re.compile(r"^(\d+|-)\t(\d+|-)\t(.+)$", re.MULTILINE)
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

def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--from-ref", required=True)
    ap.add_argument("--to-ref", required=True)
    ap.add_argument("--max-diff-chars", type=int, default=60000)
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

    out = {
        "from_ref": args.from_ref,
        "to_ref": args.to_ref,
        "window": window,
        "commits": commits,
        "diff_excerpts": diff_excerpts,
        "excluded": {
            "low_signal_commits": low_signal,
            "skipped_paths": sorted(skipped_paths),
        },
    }
    print(json.dumps(out, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
