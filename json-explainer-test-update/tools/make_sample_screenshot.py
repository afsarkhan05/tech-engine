#!/usr/bin/env python3
"""Generates public/images/sample-dashboard.png, a made-up monitoring dashboard used by the sample topic.
Replace it with a real screenshot (PNG, 1920 px wide or more) and adjust the callout percentages."""
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "images", "sample-dashboard.png")


def font(size, bold=False):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/System/Library/Fonts/Helvetica.ttc", "C:\\Windows\\Fonts\\arial.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def panel(d, x, y, w, h, title):
    px, py, pw, ph = (int(v) for v in (x / 100 * W, y / 100 * H, w / 100 * W, h / 100 * H))
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill="#161B22", outline="#30363D", width=2)
    d.text((px + 24, py + 18), title, font=font(26, True), fill="#C9D1D9")
    return px, py, pw, ph


img = Image.new("RGB", (W, H), "#0B0E14")
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 78], fill="#111827")
d.text((36, 22), "Database overview   |   prod-eu-west   |   last 15 minutes", font=font(30, True), fill="#E5E7EB")

x, y, w, h = panel(d, 2, 16, 62, 46, "Postgres CPU (%)")
vals = [20, 22, 21, 23, 95, 98, 97, 60, 30, 24]
pts = [(x + 50 + i * (w - 100) / (len(vals) - 1), y + h - 50 - v / 100 * (h - 120)) for i, v in enumerate(vals)]
for g in (0, 25, 50, 75, 100):
    gy = y + h - 50 - g / 100 * (h - 120)
    d.line([(x + 50, gy), (x + w - 30, gy)], fill="#2D333B", width=1)
    d.text((x + 8, gy - 12), str(g), font=font(20), fill="#6B7280")
d.line(pts, fill="#F87171", width=6, joint="curve")
for p in pts:
    d.ellipse([p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7], fill="#F87171")

x, y, w, h = panel(d, 66, 16, 32, 46, "Connection pool (HikariCP)")
d.text((x + 24, y + 90), "10 / 10", font=font(96, True), fill="#F87171")
d.text((x + 24, y + 215), "active connections", font=font(28), fill="#9CA3AF")
d.rounded_rectangle([x + 24, y + 290, x + w - 24, y + 330], radius=20, fill="#2D333B")
d.rounded_rectangle([x + 24, y + 290, x + w - 24, y + 330], radius=20, fill="#F87171")
d.text((x + 24, y + 360), "threads waiting: 3,874", font=font(30, True), fill="#FACC15")

x, y, w, h = panel(d, 2, 66, 48, 30, "p99 latency")
d.text((x + 30, y + 80), "4.8 s", font=font(120, True), fill="#F87171")
d.text((x + 30, y + 230), "was 5 ms before the key expired", font=font(26), fill="#9CA3AF")

x, y, w, h = panel(d, 52, 66, 46, 30, "Errors")
d.text((x + 30, y + 90), "1,243", font=font(100, True), fill="#FACC15")
d.text((x + 30, y + 220), "Connection is not available, timed out", font=font(24), fill="#9CA3AF")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT)
print("wrote", OUT)
