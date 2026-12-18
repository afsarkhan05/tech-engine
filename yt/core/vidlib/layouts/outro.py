from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text, pulse_play


@layout("outro")
def outro(sc, d, H, cy):
    T = theme.cur
    channel = d.get("channel_name", "the channel")
    prompt = label_text(f"Enjoyed this deep dive? Support {channel}", 30, color=T.muted, weight=BOLD)

    def glyph(kind, color):
        if kind == "like":
            return Text("♥", font_size=34, color=color)
        if kind == "sub":
            return Triangle(color=color, fill_color=color, fill_opacity=1, stroke_width=0).scale(0.2).rotate(-PI / 2)
        return Arrow(LEFT * 0.2 + DOWN * 0.15, RIGHT * 0.2 + UP * 0.15, buff=0, color=color, stroke_width=5,
                     max_tip_length_to_length_ratio=0.5)

    specs = [("like", "LIKE", "Helps more engineers find it", "blue"),
             ("sub", "SUBSCRIBE", "New deep dive every week", "red"),
             ("share", "SHARE", "Send it to a teammate", "green")]
    btns = VGroup()
    for kind, label, sub, color in specs:
        style = theme.pal(color)
        ic = glyph(kind, style["stroke"])
        t1 = label_text(label, 28, weight=BOLD)
        t2 = label_text(sub, 17, color=T.muted)
        txt = VGroup(t1, t2).arrange(DOWN, buff=0.08)
        body = VGroup(ic, txt).arrange(RIGHT, buff=0.3)
        box = RoundedRectangle(corner_radius=0.18, width=max(3.6, body.width + 0.7), height=1.7,
                               color=style["stroke"], fill_color=style["fill"], fill_opacity=1, stroke_width=3)
        body.move_to(box.get_center())
        btns.add(VGroup(box, body))
    btns.arrange(RIGHT, buff=0.4)
    full = VGroup(prompt, btns).arrange(DOWN, buff=0.55)
    fit_to_safe_zone(full, H * 0.85, cy, max_width=12.6)
    sc.play(FadeIn(prompt, shift=DOWN * 0.15), run_time=0.6)
    for i, b in enumerate(btns):
        sc.at({}, i, len(btns), lo=0.25, hi=0.95)
        sc.play(FadeIn(b, scale=0.88), run_time=0.5)
        pulse_play(sc, b, run_time=0.45)
