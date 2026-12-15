import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "writing-release-notes" / "scripts" / "collect_changes.py"

def git(repo, *args, date=None):
    env = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date} if date else {}
    import os
    subprocess.run(["git", "-C", str(repo), *args], check=True,
                   capture_output=True, env={**os.environ, **env})

def make_repo(tmp):
    repo = Path(tmp) / "r"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "T"); git(repo, "config", "user.email", "t@t.t")
    (repo / "a.js").write_text("track('one')\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: base", date="2026-05-01T09:00:00 +0000")
    git(repo, "tag", "v1")
    (repo / "a.js").write_text("track('one')\ntrack('two')\n")
    (repo / "package-lock.json").write_text("{}\n" * 500)
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: add two", date="2026-06-01T09:00:00 +0000")
    (repo / "b.js").write_text("x\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "chore: noise", date="2026-06-01T10:00:00 +0000")
    git(repo, "tag", "v2")
    return repo

def collect(repo, *extra):
    r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo),
                        "--from-ref", "v1", "--to-ref", "v2", *extra],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def make_budget_repo(tmp):
    repo = Path(tmp) / "r"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "T"); git(repo, "config", "user.email", "t@t.t")
    (repo / "big.js").write_text("x\n")
    (repo / "small.js").write_text("x\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: base", date="2026-05-01T09:00:00 +0000")
    git(repo, "tag", "v1")
    (repo / "big.js").write_text("x\n" * 100)        # high churn
    (repo / "small.js").write_text("x\ny\n")         # low churn, would fit alone
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: churn", date="2026-06-01T09:00:00 +0000")
    git(repo, "tag", "v2")
    return repo

def make_binary_repo(tmp):
    repo = Path(tmp) / "r"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "T"); git(repo, "config", "user.email", "t@t.t")
    (repo / "a.js").write_text("track('one')\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: base", date="2026-05-01T09:00:00 +0000")
    git(repo, "tag", "v1")
    (repo / "asset.bin").write_bytes(bytes(range(256)))
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: add binary asset", date="2026-06-01T09:00:00 +0000")
    git(repo, "tag", "v2")
    return repo

def make_followon_repo(tmp):
    """Simulates a staggered multi-ticket feature. v1 (like make_repo's own
    "base" commit) is a bootstrap outside the v1..v2 range collect() reads --
    every ticketed commit below must land strictly after it, a mistake this
    fixture got wrong on its first draft (TICK-100 sat ON v1 and was silently
    excluded from every result -- caught by the tests failing, not inspection).

    TICK-100 -> TICK-200 (same dir, +14d) -> TICK-300 (same dir, +23d vs 200)
    chain end to end via connected components. TICK-400 shares that directory
    but lands +55d after TICK-300 -- outside the window, stays ungrouped.
    TICK-500 is close in time to TICK-100 but in an unrelated directory --
    no shared surface, stays ungrouped. TICK-600/700 are two separate
    mentions in one commit, in a third directory, forming their own
    2-member island. One commit carries no ticket key at all."""
    repo = Path(tmp) / "r"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "T"); git(repo, "config", "user.email", "t@t.t")
    (repo / "src" / "chain").mkdir(parents=True)
    (repo / "src" / "lonely").mkdir(parents=True)
    (repo / "src" / "multi").mkdir(parents=True)
    (repo / "src" / "misc").mkdir(parents=True)
    (repo / "src" / "chain" / "a.js").write_text("0\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: bootstrap, no ticket",
        date="2026-05-01T09:00:00 +0000")
    git(repo, "tag", "v1")

    (repo / "src" / "chain" / "a.js").write_text("1\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(TICK-100): base",
        date="2026-06-01T09:00:00 +0000")

    (repo / "src" / "chain" / "a.js").write_text("2\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(TICK-200): follow-on",
        date="2026-06-15T09:00:00 +0000")  # +14d vs TICK-100

    (repo / "src" / "chain" / "b.js").write_text("3\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(TICK-300): chained follow-on",
        date="2026-07-08T09:00:00 +0000")  # +23d vs TICK-200, +37d vs TICK-100 alone

    (repo / "src" / "chain" / "c.js").write_text("4\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(TICK-400): too late",
        date="2026-09-01T09:00:00 +0000")  # +55d vs TICK-300

    (repo / "src" / "lonely" / "d.js").write_text("5\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(TICK-500): unrelated surface",
        date="2026-06-02T09:00:00 +0000")  # 1d after TICK-100 but a different directory

    (repo / "src" / "multi" / "e.js").write_text("6\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "fixes TICK-600, follows up TICK-700",
        date="2026-06-03T09:00:00 +0000")

    (repo / "src" / "misc" / "f.js").write_text("7\n")
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: untracked cleanup, no ticket",
        date="2026-06-04T09:00:00 +0000")
    git(repo, "tag", "v2")
    return repo

class TestFollowonGroups(unittest.TestCase):
    def test_chain_links_via_connected_components(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_followon_repo(tmp))
            groups = out["possible_release_groups"]
            chain = next((g for g in groups if "TICK-100" in g["tickets"]), None)
            self.assertIsNotNone(chain, groups)
            # TICK-300 links to the group via TICK-200, even though TICK-300
            # is 37 days from TICK-100 alone -- past the window pairwise.
            self.assertEqual(sorted(chain["tickets"]), ["TICK-100", "TICK-200", "TICK-300"])
            self.assertIn("src/chain", chain["shared_dirs"])

    def test_too_far_apart_not_grouped(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_followon_repo(tmp))
            grouped_tickets = {t for g in out["possible_release_groups"] for t in g["tickets"]}
            self.assertNotIn("TICK-400", grouped_tickets)

    def test_no_shared_directory_not_grouped(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_followon_repo(tmp))
            grouped_tickets = {t for g in out["possible_release_groups"] for t in g["tickets"]}
            self.assertNotIn("TICK-500", grouped_tickets)

    def test_multiple_ticket_mentions_in_one_commit_both_clustered(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_followon_repo(tmp))
            self.assertIn("TICK-600", out["ticket_clusters"])
            self.assertIn("TICK-700", out["ticket_clusters"])
            same_sha = out["ticket_clusters"]["TICK-600"]["shas"]
            self.assertEqual(same_sha, out["ticket_clusters"]["TICK-700"]["shas"])

    def test_commit_without_ticket_key_absent_from_clusters(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_followon_repo(tmp))
            all_shas_in_clusters = {s for c in out["ticket_clusters"].values() for s in c["shas"]}
            untracked_subjects = [c["subject"] for c in out["commits"]
                                   if c["sha"] not in all_shas_in_clusters]
            self.assertIn("feat: untracked cleanup, no ticket", untracked_subjects)

    def test_popular_shared_directory_does_not_merge_unrelated_tickets(self):
        # A directory touched by many distinct tickets (a shared component
        # folder, in real terms) must not count as evidence on its own --
        # this is a false-positive shape seen in a real batch, where one
        # shared component directory touched by most tickets merged many
        # unrelated features into one blob.
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "r"
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            git(repo, "config", "user.name", "T"); git(repo, "config", "user.email", "t@t.t")
            (repo / "src" / "shared").mkdir(parents=True)
            (repo / "src" / "shared" / "hub.js").write_text("0\n")
            git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: bootstrap, no ticket",
                date="2026-05-01T09:00:00 +0000")
            git(repo, "tag", "v1")
            # 6 distinct tickets, all touching the SAME shared directory
            # (but different files within it, so no file-level overlap
            # either), all within the default 30d window of each other.
            for i in range(6):
                (repo / "src" / "shared" / f"f{i}.js").write_text(f"{i}\n")
                git(repo, "add", "-A")
                git(repo, "commit", "-q", "-m", f"feat(HUB-{i}): touch the shared dir",
                    date=f"2026-06-{i+1:02d}T09:00:00 +0000")
            git(repo, "tag", "v2")
            out = collect(repo)
            grouped = {t for g in out["possible_release_groups"] for t in g["tickets"]}
            self.assertEqual(grouped, set(), out["possible_release_groups"])

    def test_shared_file_groups_even_when_directory_is_too_popular(self):
        # Two tickets that touch the exact same FILE inside an otherwise
        # too-popular shared directory should still link -- file-level
        # overlap is a separate, stronger signal from directory overlap.
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "r"
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            git(repo, "config", "user.name", "T"); git(repo, "config", "user.email", "t@t.t")
            (repo / "src" / "shared").mkdir(parents=True)
            (repo / "src" / "shared" / "hub.js").write_text("0\n")
            git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat: bootstrap, no ticket",
                date="2026-05-01T09:00:00 +0000")
            git(repo, "tag", "v1")
            for i in range(6):  # same 6-ticket dir-popularity noise as above
                (repo / "src" / "shared" / f"f{i}.js").write_text(f"{i}\n")
                git(repo, "add", "-A")
                git(repo, "commit", "-q", "-m", f"feat(HUB-{i}): touch the shared dir",
                    date=f"2026-06-{i+1:02d}T09:00:00 +0000")
            # HUB-100 and HUB-200 both touch the exact same file, close in time.
            (repo / "src" / "shared" / "specific.js").write_text("a\n")
            git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(HUB-100): specific file",
                date="2026-07-01T09:00:00 +0000")
            (repo / "src" / "shared" / "specific.js").write_text("b\n")
            git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "feat(HUB-200): same specific file",
                date="2026-07-10T09:00:00 +0000")
            git(repo, "tag", "v2")
            out = collect(repo)
            group = next((g for g in out["possible_release_groups"] if "HUB-100" in g["tickets"]), None)
            self.assertIsNotNone(group, out["possible_release_groups"])
            self.assertEqual(sorted(group["tickets"]), ["HUB-100", "HUB-200"])
            self.assertIn("src/shared/specific.js", group["shared_files"])

    def test_followon_days_flag_narrows_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_followon_repo(tmp)
            out = collect(repo, "--followon-days", "10")  # narrower than the 14d TICK-100/200 gap
            grouped_tickets = {t for g in out["possible_release_groups"] for t in g["tickets"]}
            self.assertNotIn("TICK-100", grouped_tickets)
            self.assertNotIn("TICK-200", grouped_tickets)

class TestCollect(unittest.TestCase):
    def test_structure_and_filtering(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_repo(tmp))
            self.assertEqual(len(out["commits"]), 1)               # chore excluded
            self.assertEqual(out["excluded"]["low_signal_commits"][0]["subject"], "chore: noise")
            paths = [d["path"] for d in out["diff_excerpts"]]
            self.assertIn("a.js", paths)
            self.assertNotIn("package-lock.json", paths)           # lockfile skipped
            self.assertEqual(out["window"]["start"][:10], "2026-06-01")

    def test_budget_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_repo(tmp), "--max-diff-chars", "10")
            total = sum(d["chars"] for d in out["diff_excerpts"])
            self.assertLessEqual(total, 10)
            self.assertTrue(out["excluded"]["skipped_paths"])

    def test_budget_stops_at_first_overflow_no_backfill(self):
        # big.js (high churn) doesn't fit the budget; small.js (low churn,
        # would fit on its own) must NOT be backfilled after big.js is
        # skipped — churn order, not best-fit packing.
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_budget_repo(tmp), "--max-diff-chars", "200")
            paths = [d["path"] for d in out["diff_excerpts"]]
            self.assertNotIn("small.js", paths)
            self.assertIn("big.js", out["excluded"]["skipped_paths"])
            self.assertIn("small.js", out["excluded"]["skipped_paths"])

    def test_binary_file_recorded_as_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = collect(make_binary_repo(tmp))
            self.assertIn("asset.bin", out["excluded"]["skipped_paths"])
            all_files = [f["path"] for c in out["commits"] for f in c["files"]]
            self.assertNotIn("asset.bin", all_files)
            self.assertNotIn("asset.bin", [d["path"] for d in out["diff_excerpts"]])

if __name__ == "__main__":
    unittest.main()
