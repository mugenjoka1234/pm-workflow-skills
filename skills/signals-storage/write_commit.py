#!/usr/bin/env python3
"""Atomically commit one or more files to a GitHub repo via the Git Data API.

Part of the ship-to-signal signals-storage contract (see ../signals-storage.md):
when artifacts live in a separate signals repo, every write goes through this
script so no local clone is required. It builds a blob per file, one tree,
one commit, and moves the branch ref, all via `gh api` -- reusing the gh
CLI's already-authenticated session, so there is no new credential to manage.
One call handles a single file or several that need to land together as one
atomic commit; the sequence is the same either way.

The target repo is always supplied by the caller (--repo owner/name, from the
user's own config). Nothing about the destination is hardcoded here.

Usage:
    write_commit.py --repo your-org/ship-to-signal-data --branch main \
        --message "Add experiment doc: checkout-one-step-signup" \
        --file /tmp/checkout-one-step-signup.md:signals/experiments/checkout-one-step-signup.md \
        --file /tmp/checkout-one-step-signup.html:signals/experiments/checkout-one-step-signup.html \
        [--dry-run]

Prints the resulting commit URL on success. With --dry-run, prints the API
calls it would make and touches nothing.
"""
import argparse
import base64
import json
import subprocess
import sys


def gh_api(method, path, payload=None, dry_run=False, dry_run_note=None,
           allow_empty_repo=False):
    """Run one `gh api` call and return the parsed JSON response.

    Exits with the gh stderr on failure, except that an empty-repo response
    returns None when allow_empty_repo is set (the caller handles first-commit
    creation). In dry-run mode, prints the call and returns None.
    """
    if dry_run:
        print(f"[dry-run] {method} {path}"
              + (f" -- {dry_run_note}" if dry_run_note else ""))
        return None
    cmd = ["gh", "api", path, "--method", method]
    stdin = None
    if payload is not None:
        cmd += ["--input", "-"]
        stdin = json.dumps(payload)
    result = subprocess.run(cmd, input=stdin, capture_output=True, text=True)
    if result.returncode != 0:
        if allow_empty_repo and "repository is empty" in result.stderr.lower():
            return None
        sys.exit(f"gh api {method} {path} failed:\n{result.stderr}")
    return json.loads(result.stdout) if result.stdout.strip() else {}


def build_commit(repo, branch, message, file_pairs, dry_run=False):
    """Commit file_pairs [(local_path, repo_path), ...] to repo@branch.

    Returns the commit URL. Handles a brand-new, zero-commit repo (GitHub
    returns 409 "Git Repository is empty" for the ref lookup) by building the
    first commit with no base tree and no parent, then creating the branch
    ref instead of moving it. The bootstrap flow in signals-storage.md
    normally creates the repo with an initial README commit, so this is a
    safety net for adopted-but-empty repos.
    """
    ref = gh_api("GET", f"repos/{repo}/git/ref/heads/{branch}",
                 dry_run=dry_run, dry_run_note=f"read current tip of {branch}",
                 allow_empty_repo=True)
    is_empty_repo = not dry_run and ref is None
    if dry_run:
        base_commit_sha = "DRY_RUN_COMMIT_SHA"
    elif is_empty_repo:
        base_commit_sha = None
    else:
        base_commit_sha = ref["object"]["sha"]

    if base_commit_sha:
        commit = gh_api("GET", f"repos/{repo}/git/commits/{base_commit_sha}",
                        dry_run=dry_run, dry_run_note="read base tree sha")
        base_tree_sha = "DRY_RUN_TREE_SHA" if dry_run else commit["tree"]["sha"]
    else:
        base_tree_sha = None

    tree_entries = []
    for local_path, repo_path in file_pairs:
        if dry_run:
            print(f"[dry-run] blob for {local_path} -> {repo_path}")
            blob_sha = "DRY_RUN_BLOB_SHA"
        else:
            with open(local_path, "rb") as fh:
                content_b64 = base64.b64encode(fh.read()).decode()
            blob = gh_api("POST", f"repos/{repo}/git/blobs",
                          payload={"content": content_b64, "encoding": "base64"})
            blob_sha = blob["sha"]
        tree_entries.append({"path": repo_path, "mode": "100644",
                             "type": "blob", "sha": blob_sha})

    tree_payload = {"tree": tree_entries}
    if base_tree_sha:
        tree_payload["base_tree"] = base_tree_sha
    tree = gh_api("POST", f"repos/{repo}/git/trees",
                  payload=tree_payload, dry_run=dry_run,
                  dry_run_note=f"tree with {len(tree_entries)} entries")
    new_tree_sha = "DRY_RUN_NEW_TREE_SHA" if dry_run else tree["sha"]

    new_commit = gh_api("POST", f"repos/{repo}/git/commits",
                        payload={"message": message, "tree": new_tree_sha,
                                 "parents": [base_commit_sha] if base_commit_sha else []},
                        dry_run=dry_run, dry_run_note="new commit")
    new_commit_sha = "DRY_RUN_NEW_COMMIT_SHA" if dry_run else new_commit["sha"]

    if is_empty_repo:
        gh_api("POST", f"repos/{repo}/git/refs",
               payload={"ref": f"refs/heads/{branch}", "sha": new_commit_sha},
               dry_run=dry_run,
               dry_run_note=f"create {branch} -> {new_commit_sha}")
    else:
        gh_api("PATCH", f"repos/{repo}/git/refs/heads/{branch}",
               payload={"sha": new_commit_sha}, dry_run=dry_run,
               dry_run_note=f"move {branch} -> {new_commit_sha}")

    return f"https://github.com/{repo}/commit/{new_commit_sha}"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True,
                        help="target repo as owner/name (from the user's config)")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--message", required=True, help="commit message")
    parser.add_argument("--file", action="append", required=True, dest="files",
                        metavar="LOCAL:REPO_PATH",
                        help="local-path:repo-path pair, repeatable")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the API calls without executing them")
    args = parser.parse_args()

    file_pairs = []
    for spec in args.files:
        if ":" not in spec:
            parser.error(f"--file expects local-path:repo-path, got: {spec}")
        local_path, repo_path = spec.split(":", 1)
        file_pairs.append((local_path, repo_path))

    print(build_commit(args.repo, args.branch, args.message, file_pairs,
                       dry_run=args.dry_run))


if __name__ == "__main__":
    main()
