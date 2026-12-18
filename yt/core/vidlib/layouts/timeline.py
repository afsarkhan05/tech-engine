import textwrap

from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text


@layout("timeline")
def timeline(sc, d, H, cy):
    T = theme.cur
    lanes = d.get("lanes", [])
    events = d.get("events", [])
    if not lanes:
        return
    bars_by_lane, rows = {}, VGroup()
    for ln in lanes:
        tag = RoundedRectangle(corner_radius=0.12, width=2.7, height=0.85, color=theme.pal("blue")["stroke"],
                               fill_color=theme.pal("blue")["fill"], fill_opacity=1.0, stroke_width=2)
        lbl = label_text(ln["label"], 22, weight=BOLD).move_to(tag.get_center())
        track = Line(LEFT * 4.8, RIGHT * 4.8, color=T.panel_stroke, stroke_width=4)
        rows.add(VGroup(VGroup(tag, lbl), track).arrange(RIGHT, buff=0.3))
        bars_by_lane[ln["id"]] = track
    rows.arrange(DOWN, buff=0.85)
    fit_to_safe_zone(rows, H * 0.9, cy, max_width=12.8)
    sc.play(FadeIn(rows), run_time=0.8)

    for i, ev in enumerate(events):
        sc.at(ev, i, len(events), lo=0.05, hi=0.95)
        track = bars_by_lane[ev["lane"]]
        style = theme.pal(ev.get("color", "green"))
        start = max(0.0, min(0.85, ev.get("start", 0.1)))
        span = max(0.12, min(0.9 - start, ev.get("width", 0.25)))
        bar = RoundedRectangle(corner_radius=0.08, width=track.width * span, height=0.66,
                               color=style["stroke"], fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.2)
        bar.move_to([track.get_left()[0] + track.width * (start + span / 2.0), track.get_center()[1], 0])
        txt = label_text(ev["label"], 16, weight=BOLD, width=18).move_to(bar.get_center())
        sc.play(FadeIn(VGroup(bar, txt), scale=0.9), run_time=0.6)
