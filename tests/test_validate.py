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

    def test_readout_needs_verdict_and_citation(self):
        bad = ROOT / "tests" / "tmp-readout.md"
        bad.write_text("# Readout — v0.2.0\n\n## metric_x\nWent up nicely.\n")
        try:
            r = run(bad)
            self.assertEqual(r.returncode, 1)
            self.assertIn("VERDICT", r.stderr)
        finally:
            bad.unlink()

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
