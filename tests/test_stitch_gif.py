import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "announcing-release" / "scripts" / "stitch_gif.py"


class TestStitchGif(unittest.TestCase):
    def test_stitches_frames_in_order(self):
        tmp = ROOT / "tests" / "tmp-stitch-gif"
        tmp.mkdir(exist_ok=True)
        try:
            paths = []
            for i, color in enumerate([(255, 0, 0), (0, 255, 0)]):
                p = tmp / f"step-{i:02d}.png"
                Image.new("RGB", (10, 10), color).save(p)
                paths.append(str(p))
            out = tmp / "out.gif"
            r = subprocess.run(
                [sys.executable, str(SCRIPT), *paths, "--out", str(out), "--frame-ms", "100"],
                capture_output=True, text=True, check=True,
            )
            result = json.loads(r.stdout)
            self.assertEqual(result["frames"], 2)
            self.assertTrue(out.exists())
            with Image.open(out) as gif:
                gif.seek(0)
                frame0 = gif.convert("RGB").getpixel((0, 0))
                gif.seek(1)
                frame1 = gif.convert("RGB").getpixel((0, 0))
            self.assertEqual(frame0, (255, 0, 0))
            self.assertEqual(frame1, (0, 255, 0))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_pads_mismatched_frame_sizes_instead_of_cropping(self):
        tmp = ROOT / "tests" / "tmp-stitch-gif-mismatched"
        tmp.mkdir(exist_ok=True)
        try:
            small = tmp / "step-00.png"
            Image.new("RGB", (10, 10), (255, 0, 0)).save(small)
            big = tmp / "step-01.png"
            Image.new("RGB", (20, 30), (0, 255, 0)).save(big)
            out = tmp / "out.gif"
            r = subprocess.run(
                [sys.executable, str(SCRIPT), str(small), str(big), "--out", str(out), "--frame-ms", "100"],
                capture_output=True, text=True, check=True,
            )
            result = json.loads(r.stdout)
            self.assertEqual(result["frames"], 2)
            with Image.open(out) as gif:
                # The GIF canvas must be sized to the max width/height across
                # inputs, not the first frame's (smaller) size.
                self.assertEqual(gif.size, (20, 30))
                gif.seek(1)
                second_frame = gif.convert("RGB")
                # A pixel inside the second frame's real content area (beyond
                # the first frame's 10x10 bounds) must still show its color —
                # proving it wasn't cropped away.
                self.assertEqual(second_frame.getpixel((15, 25)), (0, 255, 0))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
