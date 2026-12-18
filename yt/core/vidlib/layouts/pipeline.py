from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, make_node, pulse_play


@layout("pipeline")
def pipeline(sc, d, H, cy):
    stages = d.get("stages", [])
    if not stages:
        return
    round_trip = d.get("round_trip", True)
    T = theme.cur
    mobs = VGroup(*[
        make_node(s["label"], s.get("sublabel", ""), s.get("color", "blue"),
                  tag=f"Stage {i}", icon=s.get("icon", ""), min_w=1.9,
                  title_size=22, sub_size=15)
        for i, s in enumerate(stages, start=1)
    ]).arrange(RIGHT, buff=0.55)
    arrows = VGroup(*[
        Arrow(mobs[i].get_right(), mobs[i + 1].get_left(), buff=0.1, color=T.accent, stroke_width=3.2)
        for i in range(len(mobs) - 1)
    ])
    full = VGroup(mobs, arrows)
    fit_to_safe_zone(full, H * 0.8, cy, max_width=12.8, grow=1.4)

    sc.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.2) for s in mobs], lag_ratio=0.15), run_time=1.0)
    sc.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.15), run_time=0.7)

    token = VGroup(Dot(color=T.hi, radius=0.13), Text("REQ", font_size=11, weight=BOLD, color="#0F172A"))
    token[1].move_to(token[0].get_center())
    token.move_to(mobs[0].get_top() + UP * 0.28)
    sc.play(FadeIn(token, scale=0.8), run_time=0.3)
    n = len(mobs)
    for i in range(n):
        sc.at(stages[i], i, n, lo=0.05, hi=0.8)
        pulse_play(sc, mobs[i], token.animate.move_to(mobs[i].get_top() + UP * 0.28), run_time=0.6)
    if round_trip and n > 1:
        sc.sync(sc.cue_time(d.get("return_cue"), 0, 1, lo=0.8, hi=1.0))
        res = Dot(color=T.good, radius=0.13).move_to(token.get_center())
        sc.play(Transform(token, res), run_time=0.3)
        for i in range(n - 2, -1, -1):
            pulse_play(sc, mobs[i], token.animate.move_to(mobs[i].get_bottom() + DOWN * 0.28),
                       run_time=0.5, color=T.good)
    sc.play(FadeOut(token), run_time=0.3)
