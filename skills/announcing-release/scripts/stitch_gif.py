#!/usr/bin/env python3
"""Stitch an ordered sequence of PNG screenshots into an animated GIF."""
import argparse
import json
import sys

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Stitch ordered PNGs into an animated GIF")
    parser.add_argument("images", nargs="+", help="PNG paths, in the order they should play")
    parser.add_argument("--out", required=True, help="Output .gif path")
    parser.add_argument("--frame-ms", type=int, default=1200, help="Milliseconds per frame")
    args = parser.parse_args()

    frames = [Image.open(p).convert("RGB") for p in args.images]
    if frames:
        w = max(f.width for f in frames)
        h = max(f.height for f in frames)
        if any((f.width, f.height) != (w, h) for f in frames):
            padded = []
            for f in frames:
                canvas = Image.new("RGB", (w, h), (255, 255, 255))
                canvas.paste(f, (0, 0))
                padded.append(canvas)
            frames = padded
    if not frames:
        print(json.dumps({"error": "no images provided"}), file=sys.stderr)
        return 1

    frames[0].save(
        args.out,
        save_all=True,
        append_images=frames[1:],
        duration=args.frame_ms,
        loop=0,
    )
    print(json.dumps({"out": args.out, "frames": len(frames)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
