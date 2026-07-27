import subprocess, sys, tempfile, unittest, yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "framing-metrics" / "scripts" / "seed_tracking_plan.py"

class TestSeed(unittest.TestCase):
    def test_finds_events_and_skips_junk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "a.js").write_text("track('alpha', {x:1});\ntrack(\"beta\");\n")
            (root / "app" / "b.py").write_text("analytics.capture('gamma')\n")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "c.js").write_text("track('junk')\n")
            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout
            for ev in ("alpha", "beta", "gamma"):
                self.assertIn(f'- name: "{ev}"', out)
            self.assertNotIn("junk", out)
            self.assertIn("status: proposed", out)
            self.assertIn("app/a.js", out)

    def test_yaml_hostile_paths_escaped(self):
        """Test that paths with YAML-hostile characters are properly escaped."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Create dir with colon (YAML-hostile; macOS allows this at POSIX level)
            weird_dir = root / "dir:with#colon"
            weird_dir.mkdir()
            (weird_dir / "test.js").write_text("track('hostile_event')\n")

            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout

            # Parse YAML to verify it's structurally valid
            data = yaml.safe_load(out)
            self.assertIsNotNone(data)
            self.assertIn("events", data)

            # Find the hostile_event and verify its trigger path is correct
            events = {ev["name"]: ev for ev in data["events"]}
            self.assertIn("hostile_event", events)
            triggers = events["hostile_event"]["triggers"]
            self.assertEqual(len(triggers), 1)
            # The parsed path should match the original relative path
            self.assertEqual(triggers[0], "dir:with#colon/test.js")

    def test_yaml_hostile_event_name_escaped(self):
        """An event literally named 'on' must round-trip as the string 'on', not the bool True."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "c.js").write_text("track('on');\n")

            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout

            data = yaml.safe_load(out)
            names = [ev["name"] for ev in data["events"]]
            # If unescaped, YAML would parse the bare scalar `on` as boolean True instead
            # of the string "on" (YAML 1.1 bool-like scalars: on/off/yes/no/true/false).
            self.assertIn("on", names)
            self.assertNotIn(True, names)

if __name__ == "__main__":
    unittest.main()
