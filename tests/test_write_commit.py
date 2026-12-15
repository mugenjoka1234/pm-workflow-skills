#!/usr/bin/env python3
"""Tests for skills/signals-storage/write_commit.py.

Mocks subprocess.run so these run with no real repo and no gh CLI required:
they verify the blob -> tree -> commit -> ref-update sequencing, the dry-run
no-op, failure propagation, and first-commit handling for an empty repo.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "signals-storage"))
import write_commit  # noqa: E402

FAKE_GETS = {
    ("GET", "repos/your-org/ship-to-signal-data/git/ref/heads/main"):
        {"object": {"sha": "base-commit-sha"}},
    ("GET", "repos/your-org/ship-to-signal-data/git/commits/base-commit-sha"):
        {"tree": {"sha": "base-tree-sha"}},
}


def fake_run(cmd, input=None, capture_output=True, text=True):
    method = cmd[cmd.index("--method") + 1]
    path = cmd[2]
    result = MagicMock()
    result.returncode = 0
    if (method, path) in FAKE_GETS:
        result.stdout = json.dumps(FAKE_GETS[(method, path)])
    elif path.endswith("/git/blobs"):
        result.stdout = json.dumps({"sha": f"blob-sha-{len(input)}"})
    elif path.endswith("/git/trees"):
        result.stdout = json.dumps({"sha": "new-tree-sha"})
    elif path.endswith("/git/commits"):
        result.stdout = json.dumps({"sha": "new-commit-sha"})
    elif path.endswith("/git/refs/heads/main"):
        result.stdout = json.dumps({"ref": "refs/heads/main"})
    else:
        raise AssertionError(f"Unexpected gh api call: {method} {path}")
    return result


class BuildCommitTest(unittest.TestCase):
    def test_two_file_atomic_commit(self):
        with tempfile.TemporaryDirectory() as d:
            path_a = os.path.join(d, "a.md")
            path_b = os.path.join(d, "b.html")
            with open(path_a, "w") as fh:
                fh.write("doc content")
            with open(path_b, "w") as fh:
                fh.write("<html></html>")

            with patch("subprocess.run", side_effect=fake_run):
                url = write_commit.build_commit(
                    "your-org/ship-to-signal-data", "main", "test commit",
                    [(path_a, "docs/experiments/a.md"),
                     (path_b, "docs/experiments/b.html")],
                )
        self.assertEqual(
            url,
            "https://github.com/your-org/ship-to-signal-data/commit/new-commit-sha")

    def test_dry_run_never_shells_out(self):
        with patch("subprocess.run") as mock_run:
            url = write_commit.build_commit(
                "your-org/ship-to-signal-data", "main", "test commit",
                [("/nonexistent/path.md", "docs/x.md")],
                dry_run=True,
            )
        mock_run.assert_not_called()
        self.assertTrue(
            url.startswith("https://github.com/your-org/ship-to-signal-data/commit/"))

    def test_failed_call_exits_with_stderr(self):
        def failing_run(cmd, input=None, capture_output=True, text=True):
            result = MagicMock()
            result.returncode = 1
            result.stderr = "HTTP 404: Not Found"
            return result

        with patch("subprocess.run", side_effect=failing_run):
            with self.assertRaises(SystemExit) as ctx:
                write_commit.build_commit(
                    "your-org/ship-to-signal-data", "main", "test commit",
                    [("/nonexistent/path.md", "docs/x.md")],
                )
        self.assertIn("404", str(ctx.exception))

    def test_empty_repo_creates_first_commit_with_no_parent(self):
        created_tree_payload = {}
        created_commit_payload = {}

        def fake_empty_run(cmd, input=None, capture_output=True, text=True):
            method = cmd[cmd.index("--method") + 1]
            path = cmd[2]
            result = MagicMock()
            if (method, path) == ("GET",
                                  "repos/your-org/fresh-signals/git/ref/heads/main"):
                result.returncode = 1
                result.stderr = "gh: Git Repository is empty. (HTTP 409)"
                return result
            result.returncode = 0
            if path.endswith("/git/blobs"):
                result.stdout = json.dumps({"sha": "blob-sha"})
            elif path.endswith("/git/trees"):
                created_tree_payload.update(json.loads(input))
                result.stdout = json.dumps({"sha": "new-tree-sha"})
            elif path.endswith("/git/commits"):
                created_commit_payload.update(json.loads(input))
                result.stdout = json.dumps({"sha": "new-commit-sha"})
            elif path == "repos/your-org/fresh-signals/git/refs":
                self.assertEqual(method, "POST")
                self.assertEqual(json.loads(input),
                                 {"ref": "refs/heads/main", "sha": "new-commit-sha"})
                result.stdout = json.dumps({"ref": "refs/heads/main"})
            else:
                raise AssertionError(f"Unexpected gh api call: {method} {path}")
            return result

        with tempfile.TemporaryDirectory() as d:
            path_a = os.path.join(d, "a.md")
            with open(path_a, "w") as fh:
                fh.write("first commit ever")
            with patch("subprocess.run", side_effect=fake_empty_run):
                url = write_commit.build_commit(
                    "your-org/fresh-signals", "main", "bootstrap commit",
                    [(path_a, "signals/a.md")],
                )
        self.assertEqual(
            url, "https://github.com/your-org/fresh-signals/commit/new-commit-sha")
        self.assertNotIn("base_tree", created_tree_payload)
        self.assertEqual(created_commit_payload["parents"], [])


if __name__ == "__main__":
    unittest.main()
