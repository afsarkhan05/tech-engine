from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import edge_label, fit_to_safe_zone, make_node, packet_group


@layout("sequence")
def sequence(sc, d, H, cy):
    """UML-style sequence diagram: actors on top, lifelines, numbered messages."""
    T = theme.cur
    actors, msgs = d.get("actors", []), d.get("messages", [])
    if not actors:
        return
    n = len(actors)
    span = min(11.2, 3.3 * (n - 1)) if n > 1 else 0
    top = cy + H / 2 - 0.2
    xs = {}
    heads = VGroup()
    for i, a in enumerate(actors):
        x = -span / 2 + (span * i / (n - 1) if n > 1 else 0)
        xs[a["id"]] = x
        node = make_node(a["label"], "", a.get("color", "blue"), icon=a.get("icon", "")).scale(0.78)
        node.move_to([x, top - node.height / 2, 0])
        heads.add(node)
    head_bottom = min(h.get_bottom()[1] for h in heads)
    bottom = cy - H / 2 + 0.15
    lifelines = VGroup(*[
        DashedLine([xs[a["id"]], head_bottom - 0.05, 0], [xs[a["id"]], bottom, 0], color=T.panel_stroke,
                   stroke_width=2.5, dash_length=0.12)
        for a in actors
    ])
    sc.play(LaggedStart(*[FadeIn(h, shift=DOWN * 0.15) for h in heads], lag_ratio=0.12), Create(lifelines), run_time=1.0)

    dy = min(0.85, (head_bottom - bottom - 0.3) / max(1, len(msgs)))
    for i, m in enumerate(msgs):
        sc.at(m, i, len(msgs), lo=0.08, hi=0.97)
        y = head_bottom - 0.45 - i * dy
        style = theme.pal(m.get("color", "blue"))
        x1, x2 = xs[m["from"]], xs[m["to"]]
        dash = m.get("dashed", False)
        if x1 == x2:  # self message
            p0 = np.array([x1, y, 0.0])
            pts = [p0, p0 + RIGHT * 0.8, p0 + RIGHT * 0.8 + DOWN * 0.38, p0 + DOWN * 0.38]
            path = VMobject(color=style["stroke"], stroke_width=3.5).set_points_as_corners(pts[:3])
            tip = Arrow(pts[2], pts[3] + RIGHT * 0.02, buff=0, color=style["stroke"], stroke_width=3.5,
                        max_tip_length_to_length_ratio=0.5)
            arrow = VGroup(path, tip)
            lbl = edge_label(m.get("label", ""), i + 1, style, p0 + RIGHT * 0.4 + DOWN * 0.19, RIGHT)
            lbl.shift(RIGHT * (lbl.width / 2 + 0.45) - RIGHT * 0.0)
            lbl.move_to([p0[0] + 0.9 + lbl.width / 2, p0[1] - 0.19, 0])
            sc.play(Create(arrow), FadeIn(lbl, scale=0.9), run_time=0.6)
            continue
        start, end = np.array([x1, y, 0.0]), np.array([x2, y, 0.0])
        if dash:
            arrow = DashedLine(start, end, color=style["stroke"], stroke_width=3.5, dash_length=0.14)
            arrow.add_tip(ArrowTriangleFilledTip(color=style["stroke"]).scale(0.7))
        else:
            arrow = Arrow(start, end, buff=0, color=style["stroke"], stroke_width=3.5,
                          max_tip_length_to_length_ratio=0.12)
        lbl = edge_label(m.get("label", ""), i + 1, style, (start + end) / 2, UP)
        sc.play(Create(arrow), FadeIn(lbl, scale=0.9), run_time=0.55)
        pk = packet_group(style["stroke"])
        sc.play(MoveAlongPath(pk, Line(start, end)), run_time=0.4)
        sc.remove(pk)
