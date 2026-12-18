from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text


@layout("chart")
def chart(sc, d, H, cy):
    if d.get("mode", "bar") == "line":
        _line(sc, d, H, cy)
    else:
        _bar(sc, d, H, cy)


def _bar(sc, d, H, cy):
    T = theme.cur
    bars = d.get("bars", [])
    if not bars:
        return
    unit = d.get("unit", "")
    vmax = max(b["value"] for b in bars) or 1
    n = len(bars)
    bar_w = min(2.1, 10.5 / n - 0.4)
    max_h = H * 0.6
    base_y = cy - max_h / 2 - 0.1
    gap = bar_w + 0.45
    x0 = -gap * (n - 1) / 2
    baseline = Line([x0 - gap / 2 - 0.2, base_y, 0], [x0 + gap * (n - 1) + gap / 2 + 0.2, base_y, 0],
                    color=T.panel_stroke, stroke_width=3)
    sc.play(Create(baseline), run_time=0.4)
    for i, b in enumerate(bars):
        sc.at(b, i, n, lo=0.0, hi=0.95)
        style = theme.pal(b.get("color", "blue"))
        h = max(0.08, max_h * b["value"] / vmax)
        rect = RoundedRectangle(corner_radius=0.08, width=bar_w, height=h, color=style["stroke"],
                                fill_color=style["fill"], fill_opacity=1, stroke_width=3)
        rect.move_to([x0 + i * gap, base_y + h / 2, 0])
        lbl = label_text(b["label"], 22, weight=BOLD, width=max(8, int(bar_w * 6.5))).next_to(rect, DOWN, buff=0.15)
        val_s = f"{b['value']:g}{(' ' + unit) if unit else ''}"
        val = label_text(val_s, 28, color=style["stroke"], weight=BOLD).next_to(rect, UP, buff=0.12)
        sc.play(GrowFromEdge(rect, DOWN), FadeIn(lbl), run_time=0.7)
        sc.play(FadeIn(val, shift=UP * 0.1), run_time=0.3)


def _line(sc, d, H, cy):
    T = theme.cur
    series = d.get("series", [])
    xs = d.get("x_labels", [])
    if not series:
        return
    n = max(len(s["values"]) for s in series)
    vmax = _nice_max(max(max(s["values"]) for s in series))
    w, h = 10.4, H * 0.68
    axes = Axes(x_range=[0, max(1, n - 1), 1], y_range=[0, vmax, vmax / 4], x_length=w, y_length=h,
                tips=False, axis_config={"color": T.panel_stroke, "stroke_width": 3, "include_ticks": False})
    axes.move_to([0, cy + 0.15, 0])
    ticks = VGroup()
    for i, lab in enumerate(xs[:n]):
        ticks.add(label_text(lab, 17, color=T.muted).next_to(axes.c2p(i, 0), DOWN, buff=0.15))
    for frac in (0.25, 0.5, 0.75, 1.0):
        v = vmax * frac
        ticks.add(label_text(f"{v:g}", 16, color=T.muted).next_to(axes.c2p(0, v), LEFT, buff=0.15))
    unit = d.get("unit", "")
    sc.play(Create(axes), FadeIn(ticks), run_time=0.8)
    legend = VGroup()
    for i, s in enumerate(series):
        sc.at(s, i, len(series), lo=0.05, hi=0.9)
        style = theme.pal(s.get("color", "blue"))
        pts = [axes.c2p(j, v) for j, v in enumerate(s["values"])]
        line = VMobject(color=style["stroke"], stroke_width=5).set_points_as_corners(pts)
        dots = VGroup(*[Dot(p, radius=0.07, color=style["stroke"]) for p in pts])
        name = label_text(f"{s['name']}{(' (' + unit + ')') if unit else ''}", 20, color=style["stroke"], weight=BOLD)
        legend.add(name)
        legend.arrange(RIGHT, buff=0.6).next_to(axes, UP, buff=0.2)
        sc.play(Create(line, run_time=1.2), FadeIn(name), run_time=1.2)
        sc.play(FadeIn(dots), run_time=0.3)


def _nice_max(vmax):
    """Round up to a 'nice' axis maximum so ticks read 25/50/75/100 instead of 27/55/82/98."""
    import math
    raw = vmax / 4.0
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag * 4
    return vmax
