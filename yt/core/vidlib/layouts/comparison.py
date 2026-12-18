from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text


@layout("comparison")
def comparison(sc, d, H, cy):
    T = theme.cur
    cols = d.get("columns", [])
    if not cols:
        return
    col_w = 11.8 / max(1, len(cols))
    wrap = max(20, int(col_w * 7.5))
    groups, item_mobs, built = VGroup(), [], []
    for col in cols:
        style = theme.pal(col.get("color", "blue"))
        heading = label_text(col["heading"], 24, color=T.on_badge, weight=BOLD, width=wrap)
        bar = RoundedRectangle(corner_radius=0.12, width=col_w - 0.3, height=heading.height + 0.28,
                               color=style["badge"], fill_color=style["badge"], fill_opacity=1.0, stroke_width=0)
        heading.move_to(bar.get_center())
        lines = VGroup(*[
            label_text(f"✓  {it}", 21, width=wrap, line_spacing=1.15, align="left") for it in col.get("items", [])
        ]).arrange(DOWN, aligned_edge=LEFT, buff=0.24)
        content = VGroup(VGroup(bar, heading), lines).arrange(DOWN, buff=0.3)
        built.append((col, style, content, lines))
    box_h = max(3.4, max(c.height for _, _, c, _ in built) + 1.0)
    for col, style, content, lines in built:
        box = RoundedRectangle(corner_radius=0.16, width=col_w, height=box_h,
                               color=style["stroke"], fill_color=style["fill"], fill_opacity=0.75, stroke_width=2.5)
        content.move_to(box.get_center()).align_to(box, UP).shift(DOWN * 0.35)
        groups.add(VGroup(box, content))
        item_mobs.append((VGroup(box, content[0]), list(lines)))
    groups.arrange(RIGHT, buff=0.35)
    fit_to_safe_zone(groups, H * 0.92, cy, max_width=12.6)

    # frames + headings appear first, then every point is revealed in sync with the narration
    sc.play(LaggedStart(*[FadeIn(fr) for fr, _ in item_mobs], lag_ratio=0.2), run_time=0.9)
    order = []
    max_len = max(len(items) for _, items in item_mobs)
    for row in range(max_len):          # row-major so the columns are compared side by side
        for _, items in item_mobs:
            if row < len(items):
                order.append(items[row])
    for m in order:
        m.set_opacity(0)
    sc.add(*order)
    for i, m in enumerate(order):
        sc.at({}, i, len(order), lo=0.1, hi=0.97)
        sc.play(m.animate.set_opacity(1), run_time=0.5)
