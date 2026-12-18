#!/usr/bin/env python3
"""Make contact sheets (one frame per scene, taken near each scene's end) to review layouts fast.

    python core/contact_sheet.py cache_stampede            # uses build/cache_stampede/scenes/*.mp4
    python core/contact_sheet.py cache_stampede --at 0.5   # frame at 50% of each scene instead
Output: build/<slug>/sheet_1.png, sheet_2.png, ...
"""
import glob
import os
import re
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    slug = sys.argv[1]
    frac = float(sys.argv[sys.argv.index("--at") + 1]) if "--at" in sys.argv else None
    bdir = os.path.join(ROOT, "build", slug)
    files = sorted(glob.glob(os.path.join(bdir, "scenes", "scene_*.mp4")),
                   key=lambda p: int(re.search(r"scene_(\d+)_", p).group(1)))
    frames_dir = os.path.join(bdir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    imgs = []
    for i, f in enumerate(files, start=1):
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                   capture_output=True, text=True, check=True).stdout)
        t = dur * frac if frac is not None else max(0.3, dur - 0.9)
        out = os.path.join(frames_dir, f"s{i:02d}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf", "scale=800:-1", out], check=True)
        imgs.append(Image.open(out))
    per = 6
    for k in range(0, len(imgs), per):
        chunk = imgs[k:k + per]
        w, h = chunk[0].size
        sheet = Image.new("RGB", (w * 2, h * 3), "white")
        for j, im in enumerate(chunk):
            sheet.paste(im, ((j % 2) * w, (j // 2) * h))
        path = os.path.join(bdir, f"sheet_{k // per + 1}.png")
        sheet.save(path)
        print(path)


if __name__ == "__main__":
    main()
