from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import edge_geometry, edge_label, fit_to_safe_zone, make_node, pulse_play


@layout("cloud_vpc")
def cloud_vpc(sc, d, H, cy):
    T = theme.cur
    zones_data = d.get("zones", [])
    edges_data = d.get("edges", [])
    node_map, zone_groups = {}, VGroup()
    for z in zones_data:
        style = theme.pal(z.get("color", "blue"))
        z_nodes = VGroup()
        for n in z.get("nodes", []):
            mob = make_node(n["label"], n.get("sublabel", ""), n.get("color", z.get("color", "blue")),
                            tag=n.get("tag", ""), icon=n.get("icon", ""))
            node_map[n["id"]] = mob
            z_nodes.add(mob)
        z_nodes.arrange(DOWN, buff=0.35)
        z_title = Text(z["label"], font_size=17, weight=BOLD, color=style["stroke"])
        z_box = DashedVMobject(
            RoundedRectangle(corner_radius=0.2, width=max(3.6, z_nodes.width + 0.8),
                             height=max(3.2, z_nodes.height + 1.0), color=style["stroke"], stroke_width=2.5),
            num_dashes=36)
        z_nodes.move_to(z_box.get_center() + DOWN * 0.15)
        z_title.next_to(z_box.get_top(), DOWN, buff=0.14)
        zone_groups.add(VGroup(z_box, z_title, z_nodes))
    zone_groups.arrange(RIGHT, buff=2.4)
    fit_to_safe_zone(zone_groups, H * 0.92, cy, max_width=12.8, grow=1.4)
    sc.play(LaggedStart(*[FadeIn(zg, scale=0.95) for zg in zone_groups], lag_ratio=0.2), run_time=1.3)

    geometry = edge_geometry(edges_data, node_map)
    for step, edge in enumerate(edges_data, start=1):
        sc.at(edge, step - 1, len(edges_data), lo=0.08, hi=0.97)
        dst = node_map[edge["to"]]
        style = theme.pal(edge.get("color", "green"))
        s_pt, e_pt = geometry[step - 1]
        arr = Arrow(s_pt, e_pt, buff=0.1, color=style["stroke"], stroke_width=3.5)
        lbl = edge_label(edge.get("label", ""), step, style, arr.get_center(), None)
        sc.play(GrowArrow(arr), FadeIn(lbl, scale=0.9), run_time=0.7)
        dot = Dot(color=T.hi, radius=0.09)
        pulse_play(sc, dst, MoveAlongPath(dot, arr), run_time=0.7)
        sc.remove(dot)
