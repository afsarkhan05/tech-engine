from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text


@layout("bullets")
def bullets(sc, d, H, cy):
    T = theme.cur
    points = [p if isinstance(p, dict) else {"text": p} for p in d.get("points", [])]
    if not points:
        return
    items = VGroup()
    for idx, p in enumerate(points, start=1):
        badge = Circle(radius=0.28, color=T.accent, fill_color=T.accent, fill_opacity=1.0, stroke_width=0)
        num = Text(str(idx), font_size=20, weight=BOLD, color=T.on_badge).move_to(badge.get_center())
        txt = label_text(p["text"], 26, width=62, line_spacing=1.15, align="left")
        row = VGroup(VGroup(badge, num), txt).arrange(RIGHT, buff=0.25)
        card = RoundedRectangle(corner_radius=0.14, width=max(11.8, row.width + 0.6), height=row.height + 0.5,
                                color=T.card_stroke, fill_color=T.card, fill_opacity=1.0, stroke_width=1.8)
        row.move_to(card.get_left() + RIGHT * (row.width / 2 + 0.3))
        items.add(VGroup(card, row))
    items.arrange(DOWN, buff=0.3)
    fit_to_safe_zone(items, H * 0.9, cy, max_width=12.0)
    for i, (item, p) in enumerate(zip(items, points)):
        sc.at(p, i, len(items), lo=0.0, hi=0.97)
        sc.play(FadeIn(item, shift=RIGHT * 0.25), run_time=0.7)
