from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import label_text, make_icon

CHIP_COLORS = ["blue", "green", "orange", "purple", "teal", "red"]


@layout("title", header=False)
def title(sc, d, H, cy):
    """Hook / cold-open card: big title, subtitle, technology chips and icon art."""
    T = theme.cur
    channel = sc.data.get("channel_name", "")
    head = label_text(d["title"], 50, weight=BOLD, width=19, line_spacing=1.05, align="left")
    bar = Rectangle(width=1.6, height=0.12, color=T.accent, fill_color=T.accent, fill_opacity=1, stroke_width=0)
    parts = [bar, head]
    if d.get("subtitle"):
        parts.append(label_text(d["subtitle"], 28, color=T.muted, width=34, align="left"))
    left = VGroup(*parts).arrange(DOWN, aligned_edge=LEFT, buff=0.35)

    chips = VGroup()
    for i, tag in enumerate(d.get("tags", [])[:5]):
        style = theme.pal(CHIP_COLORS[i % len(CHIP_COLORS)])
        t = label_text(tag, 18, weight=BOLD, color=style["stroke"])
        bg = RoundedRectangle(corner_radius=0.2, width=t.width + 0.5, height=t.height + 0.3, color=style["stroke"],
                              fill_color=style["fill"], fill_opacity=1, stroke_width=2)
        t.move_to(bg.get_center())
        chips.add(VGroup(bg, t))
    chips.arrange(RIGHT, buff=0.25)
    if len(chips):
        left = VGroup(left, chips).arrange(DOWN, aligned_edge=LEFT, buff=0.55)
    left.to_edge(LEFT, buff=0.9).shift(UP * 0.1)

    art = VGroup()
    for i, (kind, color) in enumerate(zip(d.get("icons", ["server", "db", "cache"]), ["blue", "green", "orange"])):
        style = theme.pal(color)
        disc = Circle(radius=0.85, color=style["stroke"], fill_color=style["fill"], fill_opacity=1, stroke_width=3)
        ic = make_icon(kind, style["stroke"]).scale(1.7).move_to(disc.get_center())
        art.add(VGroup(disc, ic))
    if len(art):
        art.arrange(DOWN, buff=0.35).to_edge(RIGHT, buff=1.4)
        if len(art) > 1:
            art[1].shift(LEFT * 0.9)

    sc.play(GrowFromEdge(bar, LEFT), run_time=0.5)
    sc.play(FadeIn(head, shift=UP * 0.25), LaggedStart(*[FadeIn(a, scale=0.8) for a in art], lag_ratio=0.2), run_time=0.9)
    if d.get("subtitle"):
        sc.at({}, 0, 3, lo=0.1, hi=0.5)
        sc.play(FadeIn(parts[2], shift=UP * 0.15), run_time=0.6)
    for i, chip in enumerate(chips):
        sc.at({}, i, max(1, len(chips)), lo=0.3, hi=0.95)
        sc.play(FadeIn(chip, scale=0.85), run_time=0.4)
    if channel:
        brand = label_text(channel, 20, color=T.muted, weight=BOLD).to_corner(DL, buff=0.5)
        sc.play(FadeIn(brand), run_time=0.4)
