import subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATE = ROOT / "spec" / "validate.py"
EX = ROOT / "spec" / "examples"

def run(*paths):
    return subprocess.run([sys.executable, str(VALIDATE), *map(str, paths)],
                          capture_output=True, text=True)

class TestValidate(unittest.TestCase):
    def test_golden_examples_pass(self):
        r = run(*sorted(EX.iterdir()))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_required_key_fails(self):
        bad = ROOT / "tests" / "tmp-shipped-changes.json"
        bad.write_text('{"spec_version": 1, "release_id": "x", "changes": []}')  # no window
        try:
            r = run(bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("window", r.stderr)
        finally:
            bad.unlink()

    def test_bad_enum_fails(self):
        good = (EX / "metric-proposals.yaml").read_text()
        bad = ROOT / "tests" / "tmp-metric-proposals.yaml"
        bad.write_text(good.replace("expected_direction: up", "expected_direction: sideways"))
        try:
            r = run(bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("expected_direction", r.stderr)
        finally:
            bad.unlink()

    def test_risk_flag_without_reason_fails(self):
        good = (EX / "metric-proposals.yaml").read_text()
        bad = ROOT / "tests" / "tmp-risk-flag-metric-proposals.yaml"
        bad.write_text(good.replace("data_requests: [dr-2]", "data_requests: [dr-2]\n    risk_flag: true"))
        try:
            r = run(bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("mp-2", r.stderr)
            self.assertIn("risk_reason", r.stderr)
        finally:
            bad.unlink()

    def test_announcement_brief_missing_release_id_fails(self):
        bad = ROOT / "tests" / "tmp-announcement-brief.yaml"
        bad.write_text("spec_version: 1\ntitle: X\n")
        try:
            r = run(bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("release_id", r.stderr)
        finally:
            bad.unlink()

    def test_readout_needs_verdict_and_citation(self):
        bad = ROOT / "tests" / "tmp-readout.md"
        bad.write_text("# Readout — v0.2.0\n\n## metric_x\nWent up nicely.\n")
        try:
            r = run(bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("VERDICT", r.stderr)
        finally:
            bad.unlink()

    def test_shared_window_across_many_changes_in_bundled_release_fails(self):
        # Regression fixture for a real defect shape: most proposals in one
        # metric-proposals.yaml shared one release-wide window despite the
        # release spanning 124 days across many distinct changes.
        tmpdir = ROOT / "tests" / "tmp-shared-window"
        tmpdir.mkdir(exist_ok=True)
        sc = tmpdir / "shipped-changes.json"
        mp = tmpdir / "metric-proposals.yaml"
        sc.write_text(
            '{"spec_version": 1, "release_id": "x", "changes": [], '
            '"window": {"from_ref": "a", "to_ref": "b", "start": "2026-05-01", "end": "2026-09-02"}}'
        )
        proposals = "\n".join(
            f"""  - id: mp-{i}
    change_id: chg-{i}
    primary_metric: {{name: m{i}, definition: d, event: E}}
    expected_direction: up
    window:
      baseline: {{start: 2026-08-03, end: 2026-09-01}}
      post: {{start: 2026-09-03, end: 2026-09-03}}
    rationale: r
    data_requests: []"""
            for i in range(1, 4)
        )
        mp.write_text(f"spec_version: 1\nrelease_id: x\nproposals:\n{proposals}\n")
        try:
            r = run(mp)
            self.assertEqual(r.returncode, 1)
            self.assertIn("share the identical window", r.stderr)
            self.assertIn("124 days", r.stderr)
        finally:
            sc.unlink()
            mp.unlink()
            tmpdir.rmdir()

    def test_shared_window_ok_when_release_span_short(self):
        # Same 3-changes-1-window shape, but a <=14-day release -- this is the
        # legitimate "one coherent ship moment" case and must not be flagged.
        tmpdir = ROOT / "tests" / "tmp-shared-window-short"
        tmpdir.mkdir(exist_ok=True)
        sc = tmpdir / "shipped-changes.json"
        mp = tmpdir / "metric-proposals.yaml"
        sc.write_text(
            '{"spec_version": 1, "release_id": "x", "changes": [], '
            '"window": {"from_ref": "a", "to_ref": "b", "start": "2026-08-25", "end": "2026-09-02"}}'
        )
        proposals = "\n".join(
            f"""  - id: mp-{i}
    change_id: chg-{i}
    primary_metric: {{name: m{i}, definition: d, event: E}}
    expected_direction: up
    window:
      baseline: {{start: 2026-08-03, end: 2026-09-01}}
      post: {{start: 2026-09-03, end: 2026-09-03}}
    rationale: r
    data_requests: []"""
            for i in range(1, 4)
        )
        mp.write_text(f"spec_version: 1\nrelease_id: x\nproposals:\n{proposals}\n")
        try:
            r = run(mp)
            self.assertEqual(r.returncode, 0, r.stderr)
        finally:
            sc.unlink()
            mp.unlink()
            tmpdir.rmdir()

    def test_non_artifact_release_files_pass_through(self):
        csv = ROOT / "tests" / "dr-tmp.csv"
        brief = ROOT / "tests" / "exp-tmp-brief.md"
        notes = ROOT / "tests" / "release-notes.md"
        csv.write_text("col_a,col_b\n1,2\n")
        brief.write_text("# Not a real experiment brief, just prose.\n")
        notes.write_text("# Release notes\n\nFree-form prose, no schema.\n")
        try:
            r = run(csv, brief, notes, EX / "tracking-plan.yaml")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stderr, "")
        finally:
            csv.unlink()
            brief.unlink()
            notes.unlink()

if __name__ == "__main__":
    unittest.main()
