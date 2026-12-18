#!/usr/bin/env python3
"""Generate a 1280x720 YouTube thumbnail from a project JSON (uses Pillow only).

    python core/make_thumbnail.py configuration/<topic>.json

Text comes from meta.thumbnail_text (keep it to 2-4 punchy words), falling back to the first
scene title. Icons come from the first scene when it is a "title" layout.
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from vidlib import theme  # noqa: E402

W, H = 1280, 720


def find_font(bold=True):
    for query in (["Inter:bold"] if bold else ["Inter"]) + (["DejaVu Sans:bold"] if bold else ["DejaVu Sans"]):
        try:
            path = subprocess.run(["fc-match", "-f", "%{file}", query], capture_output=True, text=True).stdout.strip()
            if path and os.path.exists(path):
                return path
        except FileNotFoundError:
            break
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
              "C:\\Windows\\Fonts\\arialbd.ttf"):
        if os.path.exists(p):
            return p
    return None


def font(size, bold=True):
    path = find_font(bold)
    return ImageFont.truetype(path, size) if path else ImageFont.load_default(size)


def wrap_fit(draw, text, max_w, max_h, start=150, min_size=60, line_gap=1.08):
    words = text.split()
    for size in range(start, min_size - 1, -6):
        f = font(size)
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textlength(trial, font=f) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
        if len(lines) * size * line_gap <= max_h and all(draw.textlength(l, font=f) <= max_w for l in lines):
            return f, lines, size * line_gap
    return font(min_size), words, min_size * line_gap


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def icon(draw, kind, cx, cy, s, color):
    if kind == "db":
        for i in range(3):
            y = cy + (i - 1) * s * 0.34
            draw.ellipse([cx - s * 0.6, y - s * 0.2, cx + s * 0.6, y + s * 0.2], fill=color, outline="white", width=3)
    elif kind == "cache":
        pts = [(0.1, -0.62), (-0.34, 0.06), (-0.02, 0.06), (-0.14, 0.62), (0.34, -0.08), (0.02, -0.08)]
        draw.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=color)
    elif kind == "server":
        for i in range(3):
            y = cy + (i - 1) * s * 0.42
            draw.rounded_rectangle([cx - s * 0.6, y - s * 0.17, cx + s * 0.6, y + s * 0.17], radius=8, fill=color)
            draw.ellipse([cx + s * 0.4, y - 5, cx + s * 0.4 + 10, y + 5], fill="white")
    else:
        draw.ellipse([cx - s * 0.45, cy - s * 0.45, cx + s * 0.45, cy + s * 0.45], fill=color)


def make(project_path):
    with open(project_path) as f:
        project = json.load(f)
    T = theme.load(project.get("theme", "light"))
    meta = project.get("meta", {})
    first = project["scenes"][0]
    text = (meta.get("thumbnail_text") or first.get("title", "")).upper()
    icons = first.get("icons", ["server", "cache", "db"]) if first.get("layout") == "title" else ["server", "cache", "db"]

    top, bottom = hexrgb(T.bg), hexrgb(T.footer_fill)
    img = Image.new("RGB", (W, H), top)
    px = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    d = ImageDraw.Draw(img)
    for gx in range(0, W, 40):
        d.line([(gx, 0), (gx, H)], fill=hexrgb(T.grid), width=1)
    for gy in range(0, H, 40):
        d.line([(0, gy), (W, gy)], fill=hexrgb(T.grid), width=1)

    d.rectangle([70, 90, 250, 106], fill=hexrgb(T.accent))
    f, lines, lh = wrap_fit(d, text, 700, 400)
    y = 130
    for line in lines:
        d.text((70, y + 5), line, font=f, fill=hexrgb(T.shadow) if T.name == "light" else (0, 0, 0))
        d.text((70, y), line, font=f, fill=hexrgb(T.text))
        y += lh
    sub = first.get("subtitle", "") or meta.get("thumbnail_subtitle", "")
    if sub:
        sf = font(40, bold=False)
        sub_lines, cur = [], ""
        for w in sub.split():
            if d.textlength((cur + " " + w).strip(), font=sf) <= 700:
                cur = (cur + " " + w).strip()
            else:
                sub_lines.append(cur)
                cur = w
        sub_lines.append(cur)
        for line in sub_lines[:2]:
            d.text((70, y + 20), line, font=sf, fill=hexrgb(T.muted))
            y += 50

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    spots = [(960, 150, "blue"), (1100, 360, "green"), (960, 570, "orange")]
    for (cx, cy, color), kind in zip(spots, icons):
        r = 105
        sd.ellipse([cx - r + 6, cy - r + 14, cx + r + 6, cy + r + 14], fill=(15, 23, 42, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")
    d = ImageDraw.Draw(img)
    for (cx, cy, color), kind in zip(spots, icons):
        st = theme.pal(color)
        r = 105
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hexrgb(st["fill"]), outline=hexrgb(st["stroke"]), width=8)
        icon(d, kind, cx, cy, 96, hexrgb(st["stroke"]))

    ch = project.get("channel_name", "")
    if ch:
        cf = font(34)
        tw = d.textlength(ch, font=cf)
        d.rounded_rectangle([60, H - 100, 60 + tw + 50, H - 40], radius=30, fill=hexrgb(T.accent))
        d.text((85, H - 94), ch, font=cf, fill="white")

    out_dir = os.path.join(ROOT, "video")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{project.get('video_name', 'video')}_thumbnail.png")
    img.save(out)
    print(f"[Thumbnail] {out}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python core/make_thumbnail.py configuration/<project>.json")
        sys.exit(1)
    make(sys.argv[1])
