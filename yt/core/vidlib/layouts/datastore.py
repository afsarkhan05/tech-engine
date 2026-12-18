from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text, make_node, pulse_play


@layout("datastore")
def datastore(sc, d, H, cy):
    T = theme.cur
    green = theme.pal("green")
    if d.get("mode", "btree") == "log":
        offsets = d.get("offsets", ["0: OrdCreated", "1: Paid", "2: Shipped", "3: Delivered"])
        cells = VGroup()
        for off in offsets:
            lbl = label_text(off, 19, weight=BOLD, width=17, mono=True)
            box = RoundedRectangle(corner_radius=0.12, width=3.0, height=1.6, color=green["stroke"],
                                   fill_color=green["fill"], fill_opacity=1.0, stroke_width=2.5)
            lbl.move_to(box.get_center())
            cells.add(VGroup(box, lbl))
        cells.arrange(RIGHT, buff=0.22)
        fit_to_safe_zone(cells, H * 0.75, cy, max_width=12.4)
        sc.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cells], lag_ratio=0.18), run_time=1.2)
        ptr = Text("▲ Consumer Offset", font_size=22, weight=BOLD, color=theme.pal("yellow")["stroke"])
        ptr.next_to(cells[0], DOWN, buff=0.25)
        sc.play(FadeIn(ptr), run_time=0.4)
        for i, c in enumerate(cells[1:], start=1):
            sc.at({}, i - 1, max(1, len(cells) - 1), lo=0.15, hi=0.97)
            pulse_play(sc, c, ptr.animate.next_to(c, DOWN, buff=0.25), run_time=0.6)
        return

    levels = d.get("levels") or [
        [{"id": "r", "label": "Root Page", "sublabel": "Keys 1..1000", "color": "purple"}],
        [{"id": "b1", "label": "Branch 1..500", "color": "blue"}, {"id": "b2", "label": "Branch 501..1000", "color": "blue"}],
        [{"id": "l1", "label": "Leaf: id=42", "sublabel": "Row Ptr 0x8F", "color": "green"},
         {"id": "l2", "label": "Leaf: id=210", "color": "teal"}, {"id": "l3", "label": "Leaf: id=890", "color": "teal"}],
    ]
    path = d.get("highlight_path", ["r", "b1", "l1"])
    node_map, rows = {}, VGroup()
    for lvl in levels:
        row = VGroup()
        for item in lvl:
            mob = make_node(item["label"], item.get("sublabel", ""), item.get("color", "blue"))
            node_map[item["id"]] = mob
            row.add(mob)
        rows.add(row.arrange(RIGHT, buff=0.45))
    rows.arrange(DOWN, buff=0.55)
    fit_to_safe_zone(rows, H * 0.88, cy, max_width=12.4, grow=1.3)
    # light connector lines parent -> children are implied by layout; draw them for clarity
    connectors = VGroup()
    for upper, lower in zip(rows[:-1], rows[1:]):
        for j, child in enumerate(lower):
            parent = upper[min(len(upper) - 1, int(j * len(upper) / len(lower)))]
            connectors.add(Line(parent.get_bottom(), child.get_top(), color=T.panel_stroke, stroke_width=3))
    connectors.set_z_index(-1)
    sc.add(connectors)
    sc.play(LaggedStart(*[FadeIn(r, shift=DOWN * 0.15) for r in rows], lag_ratio=0.25), FadeIn(connectors), run_time=1.2)
    for i in range(len(path) - 1):
        sc.at({}, i, len(path) - 1, lo=0.15, hi=0.97)
        src, dst = node_map[path[i]], node_map[path[i + 1]]
        arr = Arrow(src.get_bottom(), dst.get_top(), buff=0.08, color=T.hi, stroke_width=3.5)
        pulse_play(sc, dst, GrowArrow(arr), run_time=0.8)
