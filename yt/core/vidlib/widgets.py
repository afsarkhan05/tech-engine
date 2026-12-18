"""Reusable Manim building blocks: nodes, icons, pills, safe-zone fitting."""
import textwrap

from manim import *

from vidlib import theme


def label_text(s, size=20, color=None, weight=NORMAL, width=None, mono=False, line_spacing=1.1, align="center"):
    """Text with optional wrapping. Wrapped text is centred line-by-line unless align="left"."""
    s = textwrap.fill(str(s), width=width) if width else str(s)
    kwargs = dict(font_size=size, weight=weight, color=color or theme.cur.text, line_spacing=line_spacing)
    if mono:
        kwargs["font"] = "Monospace"
    if "\n" in s and align == "center" and not mono:
        lines = [Text(line, **{k: v for k, v in kwargs.items() if k != "line_spacing"}) for line in s.split("\n")]
        return VGroup(*lines).arrange(DOWN, buff=size * 0.0042 * line_spacing)
    return Text(s, **kwargs)


def fit_to_safe_zone(mobject, safe_height, safe_center_y, max_width=12.6, grow=1.0):
    """Shrink to fit the safe zone; with grow > 1 small content may also be scaled UP (never beyond `grow`)."""
    if grow > 1.0 and mobject.width < max_width and mobject.height < safe_height:
        mobject.scale(min(grow, max_width / mobject.width, safe_height / mobject.height))
    if mobject.width > max_width:
        mobject.scale_to_fit_width(max_width)
    if mobject.height > safe_height:
        mobject.scale_to_fit_height(safe_height)
    mobject.move_to([0, safe_center_y, 0])
    return mobject


def make_icon(kind, color, bg=None):
    """Tiny flat vector icons (about 0.5 units tall) built from Manim primitives."""
    bg = bg or theme.cur.bg
    if kind == "db":
        discs = VGroup(*[
            Ellipse(width=0.58, height=0.19, color=bg, stroke_width=1.5, fill_color=color, fill_opacity=1)
            for _ in range(3)
        ]).arrange(DOWN, buff=-0.03)
        for i, d in enumerate(discs):
            d.set_z_index(3 - i)
        return discs
    if kind == "server":
        rows = VGroup(*[
            RoundedRectangle(corner_radius=0.05, width=0.62, height=0.17, color=color,
                             stroke_width=0, fill_color=color, fill_opacity=1)
            for _ in range(3)
        ]).arrange(DOWN, buff=0.06)
        dots = VGroup(*[Dot(r.get_right() + LEFT * 0.1, radius=0.025, color=bg) for r in rows])
        return VGroup(rows, dots)
    if kind == "client":
        screen = RoundedRectangle(corner_radius=0.06, width=0.62, height=0.4, color=color, stroke_width=3.5)
        stand = Rectangle(width=0.08, height=0.1, color=color, fill_color=color, fill_opacity=1, stroke_width=0)
        base = Line(LEFT * 0.17, RIGHT * 0.17, color=color, stroke_width=3.5)
        return VGroup(screen, stand.next_to(screen, DOWN, buff=0), base.next_to(stand, DOWN, buff=0))
    if kind == "queue":
        cells = VGroup(*[
            Square(0.15, color=color, stroke_width=2.5, fill_color=color, fill_opacity=1.0 if i < 3 else 0.0)
            for i in range(4)
        ]).arrange(RIGHT, buff=0.06)
        return cells
    if kind == "cache":
        pts = [(0.09, 0.3), (-0.15, -0.02), (-0.01, -0.02), (-0.09, -0.3), (0.15, 0.03), (0.01, 0.03)]
        return Polygon(*[[x, y, 0] for x, y in pts], color=color, fill_color=color, fill_opacity=1, stroke_width=0)
    if kind == "cloud":
        parts = [
            Circle(0.14).shift(LEFT * 0.2 + DOWN * 0.03),
            Circle(0.21).shift(UP * 0.04),
            Circle(0.15).shift(RIGHT * 0.21 + DOWN * 0.02),
            RoundedRectangle(corner_radius=0.09, width=0.62, height=0.18).shift(DOWN * 0.09),
        ]
        g = VGroup(*parts)
        g.set_fill(color, 1).set_stroke(width=0)
        return g
    if kind == "user":
        head = Circle(0.1, color=color, fill_color=color, fill_opacity=1, stroke_width=0).shift(UP * 0.13)
        body = Sector(radius=0.23, angle=PI, start_angle=0, color=color, fill_color=color,
                      fill_opacity=1, stroke_width=0).shift(DOWN * 0.2)
        return VGroup(head, body)
    return VGroup()


def make_node(label, sublabel="", color_name="blue", tag="", icon="", min_w=2.5, scale=1.0, title_size=20, sub_size=14):
    style = theme.pal(color_name)
    title = label_text(label, title_size, weight=BOLD, width=18)
    parts = []
    if icon:
        ic = make_icon(icon, style["stroke"])
        if len(ic) > 0:
            parts.append(ic)
    parts.append(title)
    if sublabel:
        parts.append(label_text(sublabel, sub_size, color=theme.cur.muted, width=22))
    group = VGroup(*parts).arrange(DOWN, buff=0.1)
    box_w = max(min_w, group.width + 0.6)
    box_h = max(1.1, group.height + 0.5)
    shadow = RoundedRectangle(
        corner_radius=0.18, width=box_w, height=box_h, color=theme.cur.shadow,
        fill_color=theme.cur.shadow, fill_opacity=theme.cur.shadow_opacity, stroke_width=0,
    ).shift(DOWN * 0.07 + RIGHT * 0.07)
    box = RoundedRectangle(
        corner_radius=0.18, width=box_w, height=box_h, color=style["stroke"],
        fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.8,
    )
    group.move_to(box.get_center())
    card = VGroup(shadow, box, group)
    if tag:
        pill_txt = Text(str(tag), font_size=12, weight=BOLD, color=theme.cur.on_badge)
        pill_bg = RoundedRectangle(
            corner_radius=0.1, width=pill_txt.width + 0.24, height=pill_txt.height + 0.12,
            color=style["badge"], fill_color=style["badge"], fill_opacity=1.0, stroke_width=0,
        )
        pill_txt.move_to(pill_bg.get_center())
        card.add(VGroup(pill_bg, pill_txt).move_to(box.get_top()))
    if scale != 1.0:
        card.scale(scale)
    return card


def perimeter_points(src, dst):
    s, d = src.get_center(), dst.get_center()
    dx, dy = d[0] - s[0], d[1] - s[1]
    if abs(dx) >= abs(dy):
        return (src.get_right() if dx >= 0 else src.get_left()), (dst.get_left() if dx >= 0 else dst.get_right())
    return (src.get_top() if dy >= 0 else src.get_bottom()), (dst.get_bottom() if dy >= 0 else dst.get_top())


def edge_label(text, step, style, anchor_pt, direction):
    """Numbered pill that sits on an arrow: (badge) Label."""
    badge_c = Circle(radius=0.18, color=style["badge"], fill_color=style["badge"], fill_opacity=1, stroke_width=0)
    badge_t = Text(str(step), font_size=14, weight=BOLD, color=theme.cur.on_badge).move_to(badge_c.get_center())
    badge = VGroup(badge_c, badge_t)
    if not text:
        return badge.move_to(anchor_pt)
    lbl = label_text(text, 15, weight=BOLD, width=24)
    pill = RoundedRectangle(
        corner_radius=0.1, width=lbl.width + badge.width + 0.32,
        height=max(lbl.height, badge.height) + 0.14, color=style["stroke"],
        fill_color=theme.cur.label_bg, fill_opacity=0.97, stroke_width=1.8,
    )
    badge.move_to(pill.get_left() + RIGHT * (badge.width / 2 + 0.1))
    lbl.next_to(badge, RIGHT, buff=0.1)
    group = VGroup(pill, badge, lbl)
    if direction is None:           # sit ON the arrow, like numbered steps in system-design diagrams
        return group.move_to(anchor_pt)
    return group.next_to(anchor_pt, direction, buff=0.14)


def packet_group(color):
    dot = Dot(color=theme.cur.hi, radius=0.09)
    ring = Circle(radius=0.14, color=color, stroke_width=2).move_to(dot.get_center())
    return VGroup(dot, ring)


def edge_geometry(edges, node_map, spacing=0.55):
    """Start/end point for every edge. Edges that leave or enter the same side of a node are fanned
    out along that side so arrows and their label pills do not pile on top of each other."""
    info = []
    for e in edges:
        s, d = node_map[e["from"]], node_map[e["to"]]
        dx, dy = d.get_center()[0] - s.get_center()[0], d.get_center()[1] - s.get_center()[1]
        if abs(dx) >= abs(dy):
            sides = ("right", "left") if dx >= 0 else ("left", "right")
        else:
            sides = ("top", "bottom") if dy >= 0 else ("bottom", "top")
        info.append((e["from"], sides[0], e["to"], sides[1]))
    groups = {}
    for i, (a, sa, b, sb) in enumerate(info):
        groups.setdefault((a, sa), []).append((i, "s", b))
        groups.setdefault((b, sb), []).append((i, "d", a))
    pts = {i: [None, None] for i in range(len(edges))}
    for (nid, side), members in groups.items():
        mob = node_map[nid]
        base = {"right": mob.get_right(), "left": mob.get_left(), "top": mob.get_top(), "bottom": mob.get_bottom()}[side]
        perp = UP if side in ("left", "right") else RIGHT
        axis = 1 if side in ("left", "right") else 0
        half = (mob.height if axis == 1 else mob.width) / 2 - 0.25
        members.sort(key=lambda m: node_map[m[2]].get_center()[axis])
        m = len(members)
        for k, (i, role, _) in enumerate(members):
            off = max(-half, min(half, (k - (m - 1) / 2) * spacing))
            pts[i][0 if role == "s" else 1] = base + perp * off
    return [tuple(p) for p in pts.values()]


def pulse_play(sc, mob, *anims, run_time=0.5, color=None):
    """Highlight `mob` with a glow ring that expands and fades. Unlike Indicate it never recolours the
    node's own fill/text (Indicate made yellow-on-yellow, unreadable text), and it can run alongside
    other animations."""
    ring = SurroundingRectangle(mob, color=color or theme.cur.hi, buff=0.06, corner_radius=0.2, stroke_width=6)
    sc.add(ring)
    sc.play(*anims, ring.animate.scale(1.12).set_stroke(opacity=0), run_time=run_time)
    sc.remove(ring)
