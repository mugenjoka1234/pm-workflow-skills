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
