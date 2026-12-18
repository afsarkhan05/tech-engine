from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import edge_geometry, edge_label, fit_to_safe_zone, make_node, packet_group, pulse_play


@layout("architecture", "whiteboard")
def architecture(sc, d, H, cy):
    nodes_data = d.get("nodes", [])
    edges_data = d.get("edges", [])
    use_zoom = d.get("camera_zoom", True) and len(nodes_data) >= 3 and bool(edges_data)

    nodes, group = {}, VGroup()
    node_scale = 0.92 if len(nodes_data) >= 4 else 1.0
    for n in nodes_data:
        mob = make_node(n["label"], n.get("sublabel", ""), n.get("color", "blue"),
                        tag=n.get("tag", ""), icon=n.get("icon", ""), scale=node_scale, min_w=2.2)
        nodes[n["id"]] = mob
        group.add(mob)
    # open up the spacing so arrows are long enough to carry their numbered labels
    xs = [n.get("x", 0) for n in nodes_data]
    ys = [n.get("y", 0) for n in nodes_data]
    node_w = max(m.width for m in group)
    node_h = max(m.height for m in group)
    kx = 1.0
    if max(xs) > min(xs):
        kx = max(1.0, min(1.45, (12.0 - node_w) / (max(xs) - min(xs))))
    ky = 1.0
    if max(ys) > min(ys):
        ky = max(1.0, min(1.3, (H * 0.82 - node_h) / (max(ys) - min(ys))))
    for n in nodes_data:
        nodes[n["id"]].move_to([n.get("x", 0) * kx, n.get("y", 0) * ky, 0])
    fit_to_safe_zone(group, H * 0.86, cy, max_width=12.4)

    if any("cue" in n for n in nodes_data):
        for i, n in enumerate(nodes_data):
            sc.at(n, i, len(nodes_data), lo=0.0, hi=0.5)
            sc.play(FadeIn(nodes[n["id"]], scale=0.92), run_time=0.6)
    else:
        sc.play(LaggedStart(*[FadeIn(m, scale=0.92) for m in group], lag_ratio=0.15), run_time=1.1)

    default_w = sc.camera.frame.width
    default_c = sc.camera.frame.get_center()
    geometry = edge_geometry(edges_data, nodes)
    for step_num, edge in enumerate(edges_data, start=1):
        sc.at(edge, step_num - 1, len(edges_data), lo=0.08, hi=0.97)
        src, dst = nodes[edge["from"]], nodes[edge["to"]]
        style = theme.pal(edge.get("color", "green"))
        start_pt, end_pt = geometry[step_num - 1]
        if use_zoom:
            pair = VGroup(src, dst)
            target_w = max(7.2, pair.width * 1.65)
            sc.play(sc.camera.frame.animate.set(width=target_w).move_to(
                [pair.get_center()[0], pair.get_center()[1], 0]), run_time=0.6)
        curve = edge.get("curve", 0.0)
        if curve:
            arrow = CurvedArrow(start_pt, end_pt, angle=curve, color=style["stroke"], stroke_width=3.5)
        else:
            arrow = Arrow(start_pt, end_pt, buff=0.12, color=style["stroke"], stroke_width=3.5,
                          max_tip_length_to_length_ratio=0.16)
        mid = arrow.point_from_proportion(0.5)
        lbl = edge_label(edge.get("label", ""), edge.get("step", step_num), style, mid, None)
        sc.play(Create(arrow), FadeIn(lbl, scale=0.9), run_time=0.7)
        if edge.get("animate_packet", True):
            packets = [packet_group(style["stroke"]) for _ in range(3)]
            sc.play(LaggedStart(*[MoveAlongPath(p, arrow) for p in packets], lag_ratio=0.22), run_time=0.8)
            for p in packets:
                sc.remove(p)
            pulse_play(sc, dst, run_time=0.4)
    if use_zoom:
        sc.play(sc.camera.frame.animate.set(width=default_w).move_to(default_c), run_time=0.7)
