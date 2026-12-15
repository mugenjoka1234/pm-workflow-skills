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

    def test_skips_recorded_network_capture_fixtures(self):
        """A real codebase scan once found a coincidental match inside
        a minified third-party pixel library bundled in playwright/hars/ -- a
        recorded network capture, never real application source. Same exclusion
        category as node_modules/dist/.build, added alongside them."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "a.js").write_text("track('real_event')\n")
            (root / "playwright" / "hars").mkdir(parents=True)
            (root / "playwright" / "hars" / "capture.js").write_text(
                "event:this.EVENT_TYPE_RULE\n"
            )
            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout
            self.assertIn('- name: "real_event"', out)
            self.assertNotIn("EVENT_TYPE_RULE", out)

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

    def test_finds_enum_referenced_events_not_just_string_literals(self):
        """A real codebase's calling convention --
        EventTracker.track(UserEvents.X, ...), an enum reference, never a
        quoted string -- once produced a false-positive drift report for
        every registered event, because the old regex only matched a
        quoted-string argument. Namespaced, bare, and non-tracking ALL_CAPS
        constants (e.g. a config value passed to some unrelated call) must be
        told apart correctly."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "a.tsx").write_text(
                "EventTracker.track(UserEvents.DATE_RANGE_CLICK, { field: 'x' })\n"
                "logEvent(BARE_CONST_EVENT)\n"
                "someOtherCall(NOT_A_TRACKING_CALL)\n"
            )
            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout
            self.assertIn('- name: "DATE_RANGE_CLICK"', out)
            self.assertIn('- name: "BARE_CONST_EVENT"', out)
            # Only track/capture/logEvent/analytics.* calls count -- an unrelated
            # call with an ALL_CAPS argument must not be swept in as an event.
            self.assertNotIn("NOT_A_TRACKING_CALL", out)

    def test_ignores_bare_letters_from_minified_code_without_underscore(self):
        """Re-verifying the enum fix against a real codebase also scanned its
        checked-in playwright/hars/ recordings -- minified vendor JS full of
        single/double-letter identifiers -- and the bare enum pattern matched
        some of them (e.g. a lone "A", "E") as if they were real event names.
        A real event in this codebase is always SCREAMING_SNAKE_CASE with an
        underscore; nothing that short should ever match."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "vendor.js").write_text(
                "function e(A,E){track(A);return capture(E)}\n"
            )
            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout
            data = yaml.safe_load(out)
            names = [ev["name"] for ev in (data.get("events") or [])]
            self.assertNotIn("A", names)
            self.assertNotIn("E", names)

    def test_finds_trackevent_object_property_convention(self):
        """Two more real calling conventions seen in the wild:
        `trackEvent: UserEvents.X` and, in a different file, `dataEid: UserEvents.X`
        -- both plain object-literal properties (e.g. entries in an array of link
        configs), not function calls at all, and using two different property
        names for the same enum-reference shape."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "a.tsx").write_text(
                "{\n"
                "  key: 'ORDERS',\n"
                "  trackEvent: UserEvents.LANDING_ORDERS_CLICK,\n"
                "  href: customHrefByType('orders'),\n"
                "}\n"
            )
            (root / "app" / "b.ts").write_text(
                "{\n"
                "  messageId: 'PAYMENTS_COMPONENT.LINK.DISCOUNTS',\n"
                "  dataEid: UserEvents.PAYMENTS_BY_DISCOUNTS,\n"
                "},\n"
            )
            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(root)],
                               capture_output=True, text=True, check=True)
            out = r.stdout
            self.assertIn('- name: "LANDING_ORDERS_CLICK"', out)
            self.assertIn('- name: "PAYMENTS_BY_DISCOUNTS"', out)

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

class TestVerify(unittest.TestCase):
    def _write_repo_and_plan(self, tmp, plan_events):
        root = Path(tmp)
        (root / "app").mkdir()
        (root / "app" / "a.js").write_text("track('alpha', {x:1});\n")
        plan_path = root / "tracking-plan.yaml"
        lines = ["spec_version: 1", "project: test", "events:"]
        for ev in plan_events:
            lines.append(f"  - name: \"{ev['name']}\"")
            lines.append(f"    status: {ev['status']}")
            lines.append("    triggers:")
            for t in ev["triggers"]:
                lines.append(f"      - \"{t}\"")
            lines.append("    properties: []")
        plan_path.write_text("\n".join(lines) + "\n")
        return root, plan_path

    def test_clean_plan_exits_zero_no_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, plan_path = self._write_repo_and_plan(
                tmp, [{"name": "alpha", "status": "active", "triggers": ["app/a.js"]}]
            )
            r = subprocess.run(
                [sys.executable, str(SCRIPT), "--verify", "--repo", str(root), "--plan", str(plan_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("No drift found", r.stdout)

    def test_stale_trigger_path_is_flagged(self):
        """A registered trigger that moved/no-longer-exists must be reported, not silently passed."""
        with tempfile.TemporaryDirectory() as tmp:
            root, plan_path = self._write_repo_and_plan(
                tmp, [{"name": "alpha", "status": "active", "triggers": ["app/moved-away.js"]}]
            )
            r = subprocess.run(
                [sys.executable, str(SCRIPT), "--verify", "--repo", str(root), "--plan", str(plan_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 1)
            self.assertIn("Drift found", r.stdout)
            self.assertIn("alpha", r.stdout)
            self.assertIn("app/moved-away.js", r.stdout)

    def test_new_unregistered_call_site_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, plan_path = self._write_repo_and_plan(tmp, [])  # empty plan, but app/a.js fires 'alpha'
            r = subprocess.run(
                [sys.executable, str(SCRIPT), "--verify", "--repo", str(root), "--plan", str(plan_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 1)
            self.assertIn("not in tracking-plan.yaml", r.stdout)
            self.assertIn("alpha", r.stdout)

    def test_no_longer_flags_enum_referenced_event_as_drift(self):
        """The actual regression this fix targets: a registered event whose only
        real call site uses an enum reference must verify clean, not report every
        trigger as missing."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app").mkdir()
            (root / "app" / "a.tsx").write_text(
                "EventTracker.track(UserEvents.DATE_RANGE_CLICK, { field: 'x' })\n"
            )
            plan_path = root / "tracking-plan.yaml"
            plan_path.write_text(
                "spec_version: 1\nproject: test\nevents:\n"
                '  - name: "DATE_RANGE_CLICK"\n    status: active\n'
                '    triggers:\n      - "app/a.tsx"\n    properties: []\n'
            )
            r = subprocess.run(
                [sys.executable, str(SCRIPT), "--verify", "--repo", str(root), "--plan", str(plan_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("No drift found", r.stdout)

    def test_line_suffix_stripped_but_literal_colon_path_untouched(self):
        """':NNN' line suffixes strip for comparison; a literal colon in a path (no
        trailing digits) must not be mistaken for one — see test_yaml_hostile_paths_escaped."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weird_dir = root / "dir:with#colon"
            weird_dir.mkdir()
            (weird_dir / "test.js").write_text("track('hostile_event')\n")
            plan_path = root / "tracking-plan.yaml"
            plan_path.write_text(
                "spec_version: 1\nproject: test\nevents:\n"
                "  - name: \"hostile_event\"\n    status: active\n"
                "    triggers:\n      - \"dir:with#colon/test.js\"\n    properties: []\n"
            )
            r = subprocess.run(
                [sys.executable, str(SCRIPT), "--verify", "--repo", str(root), "--plan", str(plan_path)],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("No drift found", r.stdout)


if __name__ == "__main__":
    unittest.main()
