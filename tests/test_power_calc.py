import json, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "designing-experiments" / "scripts" / "power_calc.py"

def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

class TestPower(unittest.TestCase):
    def test_known_value(self):
        # p1=0.20, p2=0.22 (mde_rel=0.10), alpha=.05, power=.8 → n/arm ≈ 6510 (±2%)
        out = run("--baseline-rate", "0.20", "--mde-rel", "0.10", "--daily-eligible", "1000")
        self.assertAlmostEqual(out["n_per_arm"], 6510, delta=130)
        self.assertEqual(out["n_total"], out["n_per_arm"] * 2)
        self.assertEqual(out["est_duration_days"], -(-out["n_total"] // 1000))

    def test_bigger_effect_needs_fewer(self):
        small = run("--baseline-rate", "0.20", "--mde-rel", "0.05", "--daily-eligible", "1000")
        big = run("--baseline-rate", "0.20", "--mde-rel", "0.20", "--daily-eligible", "1000")
        self.assertLess(big["n_per_arm"], small["n_per_arm"])

if __name__ == "__main__":
    unittest.main()
