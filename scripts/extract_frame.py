"""extract_frame.py — pull a still frame from a video at a given timestamp.

Usage:
  python extract_frame.py --video screen.mp4 --time 50.0 --out frame.png
  python extract_frame.py --video screen.mp4 --time 50,95,120 --out frames/
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys


def extract(video, time_s, out_path):
    cmd = [
        "ffmpeg", "-y", "-ss", str(time_s), "-i", video,
        "-frames:v", "1", "-q:v", "2", out_path,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        sys.exit(r.returncode)
    print(f"  {out_path}  (t={time_s}s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--time", required=True, help="Seconds, or comma list: 50,95,120")
    ap.add_argument("--out", required=True, help="PNG file (single time) or directory (multiple times).")
    args = ap.parse_args()

    if shutil.which("ffmpeg") is None:
        sys.stderr.write("ERROR: ffmpeg not on PATH\n")
        sys.exit(1)

    times = [float(t.strip()) for t in args.time.split(",") if t.strip()]
    if len(times) == 1:
        if args.out.endswith("/") or args.out.endswith("\\"):
            os.makedirs(args.out, exist_ok=True)
            out = os.path.join(args.out, f"t{times[0]:.1f}s.png")
        else:
            os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
            out = args.out
        extract(args.video, times[0], out)
    else:
        os.makedirs(args.out, exist_ok=True)
        for t in times:
            out = os.path.join(args.out, f"t{t:.1f}s.png")
            extract(args.video, t, out)


if __name__ == "__main__":
    main()
