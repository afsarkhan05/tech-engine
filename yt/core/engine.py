import json
import os
import textwrap
from manim import *

BUILD_DIR = os.environ["VIDEO_BUILD_DIR"]
PROJECT_FILE = os.environ["VIDEO_PROJECT_FILE"]
SCENE_PAD = float(os.environ.get("SCENE_PAD", "1.5"))

with open(PROJECT_FILE) as f:
    PROJECT = json.load(f)

with open(os.path.join(BUILD_DIR, "durations.json")) as f:
    DURATIONS = json.load(f)

PALETTE = {
    "blue":   {"fill": "#172554", "stroke": "#3B82F6", "badge": "#2563EB"},
    "green":  {"fill": "#052E16", "stroke": "#22C55E", "badge": "#16A34A"},
    "red":    {"fill": "#450A0A", "stroke": "#EF4444", "badge": "#DC2626"},
    "orange": {"fill": "#431407", "stroke": "#F97316", "badge": "#EA580C"},
    "purple": {"fill": "#2E1065", "stroke": "#A855F7", "badge": "#9333EA"},
    "teal":   {"fill": "#042F2E", "stroke": "#14B8A6", "badge": "#0D9488"},
    "yellow": {"fill": "#422006", "stroke": "#EAB308", "badge": "#CA8A04"},
}

BG_COLOR = "#0B1120"
TEXT_DARK = "#F8FAFC"
TEXT_MUTED = "#94A3B8"

def make_bbg_node(label, sublabel="", color_name="blue", tag=""):
    style = PALETTE.get(color_name.lower(), PALETTE["blue"])
    wrapped_title = textwrap.fill(label, width=18)
    title = Text(wrapped_title, font_size=20, weight=BOLD, color=TEXT_DARK, line_spacing=1.1)
    if sublabel:
        wrapped_sub = textwrap.fill(sublabel, width=22)
        sub = Text(wrapped_sub, font_size=14, color=TEXT_MUTED, line_spacing=1.1)
        group = VGroup(title, sub).arrange(DOWN, buff=0.08)
    else:
        group = title
    box_w = max(2.5, group.width + 0.6)
    box_h = max(1.1, group.height + 0.5)
    shadow = RoundedRectangle(
        corner_radius=0.18,
        width=box_w,
        height=box_h,
        color="#020617",
        fill_color="#020617",
        fill_opacity=0.6,
        stroke_width=0,
    ).shift(DOWN * 0.06 + RIGHT * 0.06)
    box = RoundedRectangle(
        corner_radius=0.18,
        width=box_w,
        height=box_h,
        color=style["stroke"],
        fill_color=style["fill"],
        fill_opacity=1.0,
        stroke_width=2.8,
    )
    group.move_to(box.get_center())
    card = VGroup(shadow, box, group)
    if tag:
        pill_txt = Text(str(tag), font_size=12, weight=BOLD, color=WHITE)
        pill_bg = RoundedRectangle(
            corner_radius=0.1,
            width=pill_txt.width + 0.24,
            height=pill_txt.height + 0.12,
            color=style["badge"],
            fill_color=style["badge"],
            fill_opacity=1.0,
            stroke_width=0,
        )
        pill_txt.move_to(pill_bg.get_center())
        pill = VGroup(pill_bg, pill_txt).move_to(box.get_top())
        card.add(pill)
    return card

def get_perimeter_points(src_mob, dst_mob):
    s_center = src_mob.get_center()
    d_center = dst_mob.get_center()
    dx = d_center[0] - s_center[0]
    dy = d_center[1] - s_center[1]
    if abs(dx) >= abs(dy):
        start = src_mob.get_right() if dx >= 0 else src_mob.get_left()
        end = dst_mob.get_left() if dx >= 0 else dst_mob.get_right()
    else:
        start = src_mob.get_top() if dy >= 0 else src_mob.get_bottom()
        end = dst_mob.get_bottom() if dy >= 0 else dst_mob.get_top()
    return start, end

class GenericScene(MovingCameraScene):
    def setup(self):
        super().setup()
        self.camera.background_color = BG_COLOR
        self.scene_idx = int(os.environ["SCENE_INDEX"])
        self.total_scenes = len(PROJECT["scenes"])
        self.data = PROJECT["scenes"][self.scene_idx - 1]
        self.total_duration = DURATIONS[f"scene_{self.scene_idx}"] + SCENE_PAD

        # Subtle interactive whiteboard grid + top progress bar
        grid = NumberPlane(
            x_range=[-8, 8, 1],
            y_range=[-5, 5, 1],
            background_line_style={"stroke_color": "#1E293B", "stroke_width": 1, "stroke_opacity": 0.45},
            axis_config={"stroke_opacity": 0},
        )
        self.add(grid)

        progress_ratio = self.scene_idx / max(1, self.total_scenes)
        prog_bg = Rectangle(width=14.22, height=0.08, color="#1E293B", fill_color="#1E293B", fill_opacity=1, stroke_width=0).to_edge(UP, buff=0)
        prog_fg = Rectangle(width=14.22 * progress_ratio, height=0.08, color="#38BDF8", fill_color="#38BDF8", fill_opacity=1, stroke_width=0).align_to(prog_bg, LEFT).to_edge(UP, buff=0)
        self.add(prog_bg, prog_fg)

    def construct(self):
        layout = self.data.get("layout", "architecture")
        wrapped_header = textwrap.fill(self.data["title"], width=50)
        header = Text(wrapped_header, font_size=30, weight=BOLD, color=TEXT_DARK).to_edge(UP, buff=0.35)
        underline = Line(LEFT * 5.8, RIGHT * 5.8, color="#1E293B", stroke_width=2).next_to(header, DOWN, buff=0.15)
        header_group = VGroup(header, underline)
        self.play(FadeIn(header_group, shift=DOWN * 0.15), run_time=1.0)
        elapsed = 1.0
        footer_mob = None
        if self.data.get("footer"):
            wrapped_footer = textwrap.fill(self.data["footer"], width=72)
            ft_txt = Text(wrapped_footer, font_size=17, weight=BOLD, color="#93C5FD")
            ft_bg = RoundedRectangle(
                corner_radius=0.12,
                width=ft_txt.width + 0.5,
                height=ft_txt.height + 0.22,
                color="#1D4ED8",
                fill_color="#172554",
                fill_opacity=1.0,
                stroke_width=1.5,
            )
            ft_txt.move_to(ft_bg.get_center())
            footer_mob = VGroup(ft_bg, ft_txt).to_edge(DOWN, buff=0.3)
        top_limit = header_group.get_bottom()[1] - 0.3
        bottom_limit = (footer_mob.get_top()[1] + 0.3) if footer_mob else -3.55
        safe_height = max(3.6, top_limit - bottom_limit)
        safe_center_y = (top_limit + bottom_limit) / 2.0
        available_time = max(3.0, self.total_duration - elapsed - SCENE_PAD)
        if layout in ("architecture", "whiteboard"):
            elapsed += self.render_architecture(available_time, safe_height, safe_center_y)
        elif layout == "bullets":
            elapsed += self.render_bullets(available_time, safe_height, safe_center_y)
        elif layout == "comparison":
            elapsed += self.render_comparison(available_time, safe_height, safe_center_y)
        elif layout == "code":
            elapsed += self.render_code(available_time, safe_height, safe_center_y)
        elif layout == "outro":
            elapsed += self.render_outro(available_time, safe_height, safe_center_y)
        elif layout == "memory":
            elapsed += self.render_memory(available_time, safe_height, safe_center_y)
        elif layout == "pipeline":
            elapsed += self.render_pipeline(available_time, safe_height, safe_center_y)
        elif layout == "datastore":
            elapsed += self.render_datastore(available_time, safe_height, safe_center_y)
        elif layout == "cloud_vpc":
            elapsed += self.render_cloud_vpc(available_time, safe_height, safe_center_y)
        elif layout == "timeline":
            elapsed += self.render_timeline(available_time, safe_height, safe_center_y)
        elif layout == "screenshot":
            elapsed += self.render_screenshot(available_time, safe_height, safe_center_y)
        if footer_mob:
            self.play(FadeIn(footer_mob, shift=UP * 0.15), run_time=0.8)
            elapsed += 0.8
        self.wait(max(SCENE_PAD, self.total_duration - elapsed))

    def fit_to_safe_zone(self, mobject, safe_height, safe_center_y, max_width=12.6):
        if mobject.width > max_width:
            mobject.scale_to_fit_width(max_width)
        if mobject.height > safe_height:
            mobject.scale_to_fit_height(safe_height)
        mobject.move_to([0, safe_center_y, 0])

    def render_architecture(self, available_time, safe_height, safe_center_y):
        nodes_data = self.data.get("nodes", [])
        edges_data = self.data.get("edges", [])
        use_zoom = self.data.get("camera_zoom", True)
        steps = max(1, 1 + len(edges_data) + (1 if use_zoom and edges_data else 0))
        step_budget = available_time / steps
        nodes = {}
        node_group = VGroup()
        for n in nodes_data:
            mob = make_bbg_node(
                n["label"],
                n.get("sublabel", ""),
                n.get("color", "blue"),
                tag=n.get("tag", ""),
            )
            mob.move_to([n.get("x", 0), n.get("y", 0), 0])
            nodes[n["id"]] = mob
            node_group.add(mob)
        self.fit_to_safe_zone(node_group, safe_height * 0.84, safe_center_y, max_width=12.0)
        self.play(LaggedStart(*[FadeIn(m, scale=0.92) for m in node_group], lag_ratio=0.15), run_time=1.3)
        t = 1.3
        if step_budget > 1.3:
            pause = min(1.2, step_budget - 1.3)
            self.wait(pause)
            t += pause
        default_frame_width = self.camera.frame.width
        default_frame_center = self.camera.frame.get_center()
        for step_num, edge in enumerate(edges_data, start=1):
            src = nodes[edge["from"]]
            dst = nodes[edge["to"]]
            style = PALETTE.get(edge.get("color", "green").lower(), PALETTE["green"])
            start_pt, end_pt = get_perimeter_points(src, dst)
            step_t = 0.0
            if use_zoom and len(nodes_data) >= 3:
                pair = VGroup(src, dst)
                target_w = max(7.2, pair.width * 1.65)
                target_c = [pair.get_center()[0], pair.get_center()[1], 0]
                self.play(
                    self.camera.frame.animate.set(width=target_w).move_to(target_c),
                    run_time=0.75,
                )
                step_t += 0.75
            curve_angle = edge.get("curve", 0.0)
            if curve_angle != 0.0:
                arrow = CurvedArrow(start_pt, end_pt, angle=curve_angle, color=style["stroke"], stroke_width=3.5)
            else:
                arrow = Arrow(start_pt, end_pt, buff=0.12, color=style["stroke"], stroke_width=3.5, max_tip_length_to_length_ratio=0.16)
            anims = [Create(arrow)]
            badge_num = str(edge.get("step", step_num))
            badge_circle = Circle(radius=0.18, color=style["badge"], fill_color=style["badge"], fill_opacity=1.0, stroke_width=0)
            badge_txt = Text(badge_num, font_size=13, weight=BOLD, color=WHITE).move_to(badge_circle.get_center())
            badge = VGroup(badge_circle, badge_txt)
            mid_pt = arrow.point_from_proportion(0.5)
            offset_dir = UP if abs(end_pt[0] - start_pt[0]) >= abs(end_pt[1] - start_pt[1]) else RIGHT
            if edge.get("label"):
                wrapped_lbl = textwrap.fill(edge["label"], width=20)
                lbl = Text(wrapped_lbl, font_size=14, weight=BOLD, color=TEXT_DARK)
                pill = RoundedRectangle(
                    corner_radius=0.1,
                    width=lbl.width + badge.width + 0.32,
                    height=max(lbl.height, badge.height) + 0.14,
                    color=style["stroke"],
                    fill_color="#0F172A",
                    fill_opacity=0.96,
                    stroke_width=1.8,
                )
                badge.move_to(pill.get_left() + RIGHT * (badge.width / 2 + 0.1))
                lbl.next_to(badge, RIGHT, buff=0.1)
                lbl_group = VGroup(pill, badge, lbl).next_to(mid_pt, offset_dir, buff=0.14)
                anims.append(FadeIn(lbl_group, scale=0.9))
            else:
                badge.move_to(mid_pt)
                anims.append(FadeIn(badge, scale=0.9))
            self.play(*anims, run_time=0.95)
            step_t += 0.95
            if edge.get("animate_packet", True):
                packets = []
                for _ in range(3):
                    dot = Dot(color="#FACC15", radius=0.09)
                    ring = Circle(radius=0.14, color=style["stroke"], stroke_width=2).move_to(dot.get_center())
                    packets.append(VGroup(dot, ring))
                self.play(
                    LaggedStart(*[MoveAlongPath(p, arrow) for p in packets], lag_ratio=0.22),
                    run_time=0.95,
                )
                for p in packets:
                    self.remove(p)
                # Interactive reaction: pulse the destination node when packets arrive
                self.play(Indicate(dst, color="#FACC15", scale_factor=1.05), run_time=0.45)
                step_t += 1.4
            if step_budget > step_t:
                pause = min(1.3, step_budget - step_t)
                self.wait(pause)
                step_t += pause
            t += step_t
        if use_zoom and len(nodes_data) >= 3 and edges_data:
            self.play(
                self.camera.frame.animate.set(width=default_frame_width).move_to(default_frame_center),
                run_time=0.85,
            )
            t += 0.85
        return t

    def render_bullets(self, available_time, safe_height, safe_center_y):
        points = self.data.get("points", [])
        if not points:
            return 0.0
        items = VGroup()
        for idx, point in enumerate(points, start=1):
            badge = Circle(radius=0.22, color="#2563EB", fill_color="#2563EB", fill_opacity=1.0, stroke_width=0)
            num = Text(str(idx), font_size=16, weight=BOLD, color=WHITE).move_to(badge.get_center())
            wrapped = textwrap.fill(point, width=58)
            txt = Text(wrapped, font_size=21, color=TEXT_DARK, line_spacing=1.15)
            row = VGroup(VGroup(badge, num), txt).arrange(RIGHT, buff=0.25)
            card = RoundedRectangle(
                corner_radius=0.14,
                width=max(10.8, row.width + 0.6),
                height=row.height + 0.32,
                color="#334155",
                fill_color="#1E293B",
                fill_opacity=1.0,
                stroke_width=1.8,
            )
            row.move_to(card.get_left() + RIGHT * (row.width / 2 + 0.3))
            items.add(VGroup(card, row))
        items.arrange(DOWN, buff=0.22)
        self.fit_to_safe_zone(items, safe_height * 0.9, safe_center_y, max_width=12.0)
        step_budget = available_time / len(items)
        t = 0.0
        for item in items:
            self.play(FadeIn(item, shift=RIGHT * 0.25), run_time=0.95)
            step_t = 0.95
            if step_budget > step_t:
                pause = min(1.6, step_budget - step_t)
                self.wait(pause)
                step_t += pause
            t += step_t
        return t

    def render_comparison(self, available_time, safe_height, safe_center_y):
        cols = self.data.get("columns", [])
        if not cols:
            return 0.0
        col_w = 11.8 / max(1, len(cols))
        wrap_chars = max(20, int(col_w * 7.5))
        col_groups = VGroup()
        for col in cols:
            style = PALETTE.get(col.get("color", "blue").lower(), PALETTE["blue"])
            heading = Text(textwrap.fill(col["heading"], width=wrap_chars), font_size=21, weight=BOLD, color=WHITE)
            hdr_bar = RoundedRectangle(
                corner_radius=0.12,
                width=col_w - 0.3,
                height=heading.height + 0.28,
                color=style["badge"],
                fill_color=style["badge"],
                fill_opacity=1.0,
                stroke_width=0,
            )
            heading.move_to(hdr_bar.get_center())
            hdr_group = VGroup(hdr_bar, heading)
            lines = VGroup(
                *[
                    Text(textwrap.fill(f"✓  {item}", width=wrap_chars), font_size=17, color=TEXT_DARK, line_spacing=1.15)
                    for item in col.get("items", [])
                ]
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.24)
            content = VGroup(hdr_group, lines).arrange(DOWN, buff=0.3)
            box = RoundedRectangle(
                corner_radius=0.16,
                width=col_w,
                height=max(3.8, content.height + 0.55),
                color=style["stroke"],
                fill_color=style["fill"],
                fill_opacity=0.65,
                stroke_width=2.5,
            )
            content.move_to(box.get_center())
            col_groups.add(VGroup(box, content))
        col_groups.arrange(RIGHT, buff=0.35)
        self.fit_to_safe_zone(col_groups, safe_height * 0.92, safe_center_y, max_width=12.6)
        step_budget = available_time / len(col_groups)
        t = 0.0
        for cg in col_groups:
            self.play(FadeIn(cg, shift=UP * 0.2), run_time=1.0)
            step_t = 1.0
            if step_budget > step_t:
                pause = min(1.6, step_budget - step_t)
                self.wait(pause)
                step_t += pause
            t += step_t
        return t

    def render_code(self, available_time, safe_height, safe_center_y):
        code_lines = self.data.get("code_lines", [])
        if not code_lines:
            return 0.0
        line_mobs = VGroup(
            *[Text(line, font="Monospace", font_size=19, color="#A7F3D0") for line in code_lines]
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
        box = RoundedRectangle(
            corner_radius=0.16,
            width=max(9.8, line_mobs.width + 0.9),
            height=max(3.3, line_mobs.height + 0.8),
            color="#334155",
            fill_color="#0F172A",
            fill_opacity=1.0,
            stroke_width=2.5,
        )
        container = VGroup(box, line_mobs)
        line_mobs.move_to(box.get_center())
        self.fit_to_safe_zone(container, safe_height * 0.9, safe_center_y, max_width=12.4)
        self.play(FadeIn(box), run_time=0.8)
        t = 0.8
        step_budget = max(1.0, (available_time - t) / len(line_mobs))
        for lm in line_mobs:
            self.play(Write(lm), run_time=0.85)
            step_t = 0.85
            if step_budget > step_t:
                pause = min(1.4, step_budget - step_t)
                self.wait(pause)
                step_t += pause
            t += step_t
        return t

    def render_outro(self, available_time, safe_height, safe_center_y):
        channel_name = self.data.get("channel_name", "System Design Deep Dive")
        prompt_txt = Text(
            f"Found this breakdown helpful? Support {channel_name}:",
            font_size=24,
            weight=BOLD,
            color="#94A3B8",
        )

        buttons = [
            ("👍  LIKE", "Help the algorithm", "#3B82F6", "#172554"),
            ("🔔  SUBSCRIBE", "More system design", "#EF4444", "#450A0A"),
            ("↗  SHARE", "Send to a teammate", "#22C55E", "#052E16"),
        ]
        btn_groups = VGroup()
        for label, sub, stroke_c, fill_c in buttons:
            t1 = Text(label, font_size=22, weight=BOLD, color=WHITE)
            t2 = Text(sub, font_size=14, color="#CBD5E1")
            txt_grp = VGroup(t1, t2).arrange(DOWN, buff=0.08)
            box = RoundedRectangle(
                corner_radius=0.18,
                width=max(3.2, txt_grp.width + 0.6),
                height=max(1.35, txt_grp.height + 0.5),
                color=stroke_c,
                fill_color=fill_c,
                fill_opacity=1.0,
                stroke_width=3.0,
            )
            txt_grp.move_to(box.get_center())
            btn_groups.add(VGroup(box, txt_grp))

        btn_groups.arrange(RIGHT, buff=0.45)
        full_outro = VGroup(prompt_txt, btn_groups).arrange(DOWN, buff=0.55)
        self.fit_to_safe_zone(full_outro, safe_height * 0.85, safe_center_y, max_width=12.4)

        self.play(FadeIn(prompt_txt, shift=DOWN * 0.15), run_time=0.8)
        t = 0.8
        for btn in btn_groups:
            self.play(FadeIn(btn, scale=0.88), run_time=0.65)
            self.play(Indicate(btn, color=YELLOW, scale_factor=1.06), run_time=0.5)
            t += 1.15
        return t

    def render_memory(self, available_time, safe_height, safe_center_y):
        stack_items = self.data.get("stack", [])
        heap_items = self.data.get("heap", [])
        pointers = self.data.get("pointers", [])
        actions = self.data.get("actions", [])

        # Left Container: Thread Stack (LIFO)
        stack_title = Text("THREAD STACK (LIFO)", font_size=18, weight=BOLD, color="#38BDF8")
        stack_box = RoundedRectangle(
            corner_radius=0.16, width=4.4, height=4.4,
            color="#2563EB", fill_color="#0F172A", fill_opacity=0.9, stroke_width=2.5
        )
        stack_title.next_to(stack_box, UP, buff=0.15)
        stack_zone = VGroup(stack_box, stack_title)

        # Right Container: Shared Heap Memory
        heap_title = Text("JVM / PROCESS HEAP (RAM)", font_size=18, weight=BOLD, color="#4ADE80")
        heap_box = RoundedRectangle(
            corner_radius=0.16, width=6.4, height=4.4,
            color="#16A34A", fill_color="#0F172A", fill_opacity=0.9, stroke_width=2.5
        )
        heap_title.next_to(heap_box, UP, buff=0.15)
        heap_zone = VGroup(heap_box, heap_title)

        containers = VGroup(stack_zone, heap_zone).arrange(RIGHT, buff=1.2)
        self.fit_to_safe_zone(containers, safe_height * 0.92, safe_center_y, max_width=12.6)

        self.play(FadeIn(containers), run_time=1.0)
        t = 1.0

        stack_mobs = {}
        heap_mobs = {}
        pointer_mobs = {}

        # Build Stack Frames from bottom up
        stack_group = VGroup()
        for s in stack_items:
            style = PALETTE.get(s.get("color", "blue").lower(), PALETTE["blue"])
            addr = Text(s.get("addr", "0x7FF0"), font="Monospace", font_size=13, color="#94A3B8")
            lbl = Text(f"{s['name']} = {s.get('value', '')}", font="Monospace", font_size=15, weight=BOLD, color=WHITE)
            row = VGroup(addr, lbl).arrange(RIGHT, buff=0.22)
            cell = RoundedRectangle(
                corner_radius=0.1, width=3.9, height=0.68,
                color=style["stroke"], fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.0
            )
            row.move_to(cell.get_center())
            mob = VGroup(cell, row)
            stack_mobs[s["id"]] = mob
            stack_group.add(mob)

        if len(stack_group) > 0:
            stack_group.arrange(UP, buff=0.16).move_to(stack_box.get_bottom() + UP * (stack_group.height / 2 + 0.25))

        # Build Heap Objects in a 2-column grid inside Heap Box
        heap_group = VGroup()
        for h in heap_items:
            style = PALETTE.get(h.get("color", "green").lower(), PALETTE["green"])
            addr = Text(h.get("addr", "0x10A4"), font="Monospace", font_size=13, weight=BOLD, color="#FACC15")
            lbl = Text(textwrap.fill(h["label"], width=18), font_size=16, weight=BOLD, color=WHITE)
            sub = Text(textwrap.fill(h.get("sublabel", ""), width=22), font_size=13, color="#CBD5E1")
            content = VGroup(addr, lbl, sub).arrange(DOWN, buff=0.06)
            cell = RoundedRectangle(
                corner_radius=0.12, width=2.85, height=max(1.15, content.height + 0.35),
                color=style["stroke"], fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.2
            )
            content.move_to(cell.get_center())
            mob = VGroup(cell, content)
            heap_mobs[h["id"]] = mob
            heap_group.add(mob)

        if len(heap_group) > 0:
            heap_group.arrange_in_grid(cols=2, buff=0.28).move_to(heap_box.get_center())

        total_steps = max(1, len(stack_items) + len(heap_items) + len(pointers) + len(actions))
        step_budget = max(0.8, (available_time - t) / total_steps)

        # Animate initial stack pushes
        for s in stack_items:
            mob = stack_mobs[s["id"]]
            self.play(FadeIn(mob, shift=DOWN * 0.35), run_time=0.65)
            t += 0.65

        # Animate heap allocations
        for h in heap_items:
            mob = heap_mobs[h["id"]]
            self.play(FadeIn(mob, scale=0.88), run_time=0.65)
            t += 0.65

        # Animate reference pointers from Stack -> Heap
        for p in pointers:
            pid = f"{p['from']}->{p['to']}"
            src = stack_mobs[p["from"]]
            dst = heap_mobs[p["to"]]
            arrow = CurvedArrow(
                src.get_right(), dst.get_left(),
                angle=p.get("curve", -0.15), color="#FACC15", stroke_width=3.0
            )
            pointer_mobs[pid] = arrow
            self.play(Create(arrow), Indicate(dst, color="#FACC15", scale_factor=1.04), run_time=0.75)
            t += 0.75

        # Animate runtime events: pop_stack, dereference, gc_sweep, push_stack
        for act in actions:
            op = act.get("op")
            pause_after = min(1.2, max(0.3, step_budget - 0.9))
            if op == "pop_stack":
                sid = act["target"]
                mob = stack_mobs[sid]
                pop_badge = Text("POP!", font_size=16, weight=BOLD, color="#EF4444").next_to(mob, RIGHT, buff=0.1)
                self.play(FadeIn(pop_badge), Indicate(mob, color="#EF4444"), run_time=0.45)
                anims = [FadeOut(mob, shift=UP * 0.5), FadeOut(pop_badge)]
                for pid, arr in list(pointer_mobs.items()):
                    if pid.startswith(f"{sid}->"):
                        anims.append(FadeOut(arr))
                        del pointer_mobs[pid]
                self.play(*anims, run_time=0.65)
                t += 1.1 + pause_after
                self.wait(pause_after)
            elif op == "gc_sweep":
                hid = act["target"]
                mob = heap_mobs[hid]
                gc_tag = Text("GC FREED", font_size=15, weight=BOLD, color="#EF4444").move_to(mob.get_center())
                self.play(mob.animate.set_opacity(0.35), FadeIn(gc_tag), run_time=0.55)
                self.play(FadeOut(mob, scale=0.8), FadeOut(gc_tag), run_time=0.65)
                t += 1.2 + pause_after
                self.wait(pause_after)
            elif op == "highlight":
                target_id = act["target"]
                mob = stack_mobs.get(target_id) or heap_mobs.get(target_id)
                if mob:
                    self.play(Indicate(mob, color="#38BDF8", scale_factor=1.07), run_time=0.7)
                    t += 0.7 + pause_after
                    self.wait(pause_after)

        return t

    def render_pipeline(self, available_time, safe_height, safe_center_y):
        stages = self.data.get("stages", [])
        if not stages:
            return 0.0
        round_trip = self.data.get("round_trip", True)
        stage_mobs = VGroup()
        for idx, st in enumerate(stages, start=1):
            mob = make_bbg_node(st["label"], st.get("sublabel", ""), st.get("color", "blue"), tag=f"Stage {idx}")
            stage_mobs.add(mob)

        stage_mobs.arrange(RIGHT, buff=0.65)
        arrows = VGroup()
        for i in range(len(stage_mobs) - 1):
            arr = Arrow(stage_mobs[i].get_right(), stage_mobs[i + 1].get_left(), buff=0.1, color="#38BDF8", stroke_width=3.2)
            arrows.add(arr)

        full_pipe = VGroup(stage_mobs, arrows)
        self.fit_to_safe_zone(full_pipe, safe_height * 0.82, safe_center_y, max_width=12.5)

        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.2) for s in stage_mobs], lag_ratio=0.15), run_time=1.2)
        self.play(LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.15), run_time=0.9)
        t = 2.1

        token = VGroup(
            Dot(color="#FACC15", radius=0.13),
            Text("REQ", font_size=11, weight=BOLD, color="#0F172A")
        )
        token[1].move_to(token[0].get_center())
        token.move_to(stage_mobs[0].get_top() + UP * 0.28)
        self.play(FadeIn(token, scale=0.8), run_time=0.4)
        t += 0.4

        for i in range(len(stage_mobs)):
            self.play(
                token.animate.move_to(stage_mobs[i].get_top() + UP * 0.28),
                Indicate(stage_mobs[i], color="#FACC15", scale_factor=1.05),
                run_time=0.65,
            )
            t += 0.65

        if round_trip and len(stage_mobs) > 1:
            res_dot = Dot(color="#4ADE80", radius=0.13).move_to(token.get_center())
            self.play(Transform(token, res_dot), run_time=0.35)
            t += 0.35
            for i in range(len(stage_mobs) - 2, -1, -1):
                self.play(
                    token.animate.move_to(stage_mobs[i].get_bottom() + DOWN * 0.28),
                    Indicate(stage_mobs[i], color="#4ADE80", scale_factor=1.04),
                    run_time=0.55,
                )
                t += 0.55

        self.play(FadeOut(token), run_time=0.3)
        return t + 0.3

    def render_datastore(self, available_time, safe_height, safe_center_y):
        mode = self.data.get("mode", "btree")
        if mode == "log":
            offsets = self.data.get("offsets", ["0: OrdCreated", "1: Paid", "2: Shipped", "3: Delivered"])
            cells = VGroup()
            for off in offsets:
                lbl = Text(textwrap.fill(str(off), width=14), font="Monospace", font_size=16, weight=BOLD, color=WHITE)
                box = RoundedRectangle(corner_radius=0.1, width=2.4, height=1.2, color="#22C55E", fill_color="#052E16", fill_opacity=1.0, stroke_width=2.5)
                lbl.move_to(box.get_center())
                cells.add(VGroup(box, lbl))
            cells.arrange(RIGHT, buff=0.22)
            self.fit_to_safe_zone(cells, safe_height * 0.75, safe_center_y, max_width=12.4)
            self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in cells], lag_ratio=0.18), run_time=1.4)
            t = 1.4
            ptr = Text("▲ Consumer Offset", font_size=16, weight=BOLD, color="#FACC15").next_to(cells[0], DOWN, buff=0.25)
            self.play(FadeIn(ptr), run_time=0.5)
            t += 0.5
            for c in cells[1:]:
                self.play(ptr.animate.next_to(c, DOWN, buff=0.25), Indicate(c, color="#FACC15"), run_time=0.75)
                t += 0.75
            return t

        # Default mode: "btree" 3-tier index lookup
        levels = self.data.get("levels", [
            [{"id": "r", "label": "Root Page", "sublabel": "Keys 1..1000", "color": "purple"}],
            [{"id": "b1", "label": "Branch 1..500", "color": "blue"}, {"id": "b2", "label": "Branch 501..1000", "color": "blue"}],
            [{"id": "l1", "label": "Leaf: id=42", "sublabel": "Row Ptr 0x8F", "color": "green"}, {"id": "l2", "label": "Leaf: id=210", "color": "teal"}, {"id": "l3", "label": "Leaf: id=890", "color": "teal"}],
        ])
        highlight_path = self.data.get("highlight_path", ["r", "b1", "l1"])
        node_map = {}
        row_groups = VGroup()
        for lvl in levels:
            row = VGroup()
            for item in lvl:
                mob = make_bbg_node(item["label"], item.get("sublabel", ""), item.get("color", "blue"))
                node_map[item["id"]] = mob
                row.add(mob)
            row.arrange(RIGHT, buff=0.45)
            row_groups.add(row)

        row_groups.arrange(DOWN, buff=0.55)
        self.fit_to_safe_zone(row_groups, safe_height * 0.88, safe_center_y, max_width=12.4)
        self.play(LaggedStart(*[FadeIn(r, shift=DOWN * 0.15) for r in row_groups], lag_ratio=0.25), run_time=1.4)
        t = 1.4

        for i in range(len(highlight_path) - 1):
            src = node_map[highlight_path[i]]
            dst = node_map[highlight_path[i + 1]]
            arr = Arrow(src.get_bottom(), dst.get_top(), buff=0.08, color="#FACC15", stroke_width=3.5)
            self.play(GrowArrow(arr), Indicate(dst, color="#FACC15", scale_factor=1.06), run_time=0.85)
            t += 0.85
        return t

    def render_cloud_vpc(self, available_time, safe_height, safe_center_y):
        zones_data = self.data.get("zones", [])
        edges_data = self.data.get("edges", [])
        node_map = {}
        zone_groups = VGroup()

        for z in zones_data:
            style = PALETTE.get(z.get("color", "blue").lower(), PALETTE["blue"])
            z_nodes = VGroup()
            for n in z.get("nodes", []):
                mob = make_bbg_node(n["label"], n.get("sublabel", ""), n.get("color", z.get("color", "blue")), tag=n.get("tag", ""))
                node_map[n["id"]] = mob
                z_nodes.add(mob)
            z_nodes.arrange(DOWN, buff=0.35)
            z_title = Text(z["label"], font_size=17, weight=BOLD, color=style["stroke"])
            z_box = DashedVMobject(
                RoundedRectangle(
                    corner_radius=0.2,
                    width=max(3.6, z_nodes.width + 0.8),
                    height=max(3.2, z_nodes.height + 1.0),
                    color=style["stroke"],
                    stroke_width=2.5,
                ),
                num_dashes=36,
            )
            z_nodes.move_to(z_box.get_center() + DOWN * 0.15)
            z_title.next_to(z_box.get_top(), DOWN, buff=0.14)
            zone_groups.add(VGroup(z_box, z_title, z_nodes))

        zone_groups.arrange(RIGHT, buff=0.7)
        self.fit_to_safe_zone(zone_groups, safe_height * 0.9, safe_center_y, max_width=12.6)
        self.play(LaggedStart(*[FadeIn(zg, scale=0.95) for zg in zone_groups], lag_ratio=0.2), run_time=1.5)
        t = 1.5

        for step_num, edge in enumerate(edges_data, start=1):
            src = node_map[edge["from"]]
            dst = node_map[edge["to"]]
            style = PALETTE.get(edge.get("color", "green").lower(), PALETTE["green"])
            s_pt, e_pt = get_perimeter_points(src, dst)
            arr = Arrow(s_pt, e_pt, buff=0.1, color=style["stroke"], stroke_width=3.2)
            anims = [GrowArrow(arr)]
            if edge.get("label"):
                lbl = Text(f"{step_num}. {edge['label']}", font_size=14, weight=BOLD, color=WHITE)
                bg = BackgroundRectangle(lbl, color="#0F172A", fill_opacity=0.9, buff=0.06)
                anims.append(FadeIn(VGroup(bg, lbl).next_to(arr.get_center(), UP, buff=0.1)))
            self.play(*anims, run_time=0.9)
            dot = Dot(color="#FACC15", radius=0.09)
            self.play(MoveAlongPath(dot, arr), Indicate(dst, color="#FACC15", scale_factor=1.05), run_time=0.8)
            self.remove(dot)
            t += 1.7
        return t

    def render_timeline(self, available_time, safe_height, safe_center_y):
        lanes = self.data.get("lanes", [])
        events = self.data.get("events", [])
        if not lanes:
            return 0.0
        lane_rows = VGroup()
        lane_bars = {}
        for ln in lanes:
            lbl = Text(ln["label"], font_size=18, weight=BOLD, color=WHITE)
            tag = RoundedRectangle(corner_radius=0.1, width=2.4, height=0.65, color="#3B82F6", fill_color="#172554", fill_opacity=1.0, stroke_width=2)
            lbl.move_to(tag.get_center())
            track = Line(LEFT * 4.5, RIGHT * 4.5, color="#334155", stroke_width=3)
            row = VGroup(VGroup(tag, lbl), track).arrange(RIGHT, buff=0.3)
            lane_bars[ln["id"]] = track
            lane_rows.add(row)

        lane_rows.arrange(DOWN, buff=0.55)
        self.fit_to_safe_zone(lane_rows, safe_height * 0.88, safe_center_y, max_width=12.4)
        self.play(FadeIn(lane_rows), run_time=1.0)
        t = 1.0

        for ev in events:
            track = lane_bars[ev["lane"]]
            style = PALETTE.get(ev.get("color", "green").lower(), PALETTE["green"])
            start_frac = max(0.0, min(0.85, ev.get("start", 0.1)))
            span_frac = max(0.12, min(0.9 - start_frac, ev.get("width", 0.25)))
            bar_w = track.width * span_frac
            bar = RoundedRectangle(corner_radius=0.08, width=bar_w, height=0.48, color=style["stroke"], fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.2)
            x_pos = track.get_left()[0] + track.width * (start_frac + span_frac / 2.0)
            bar.move_to([x_pos, track.get_center()[1], 0])
            txt = Text(textwrap.fill(ev["label"], width=16), font_size=13, weight=BOLD, color=WHITE).move_to(bar.get_center())
            self.play(FadeIn(VGroup(bar, txt), scale=0.9), run_time=0.8)
            t += 0.8
        return t

    def render_screenshot(self, available_time, safe_height, safe_center_y):
        img_path = self.data.get("image_path", "")
        if not img_path or not os.path.exists(img_path):
            err = Text(f"Missing screenshot: {img_path}", font_size=24, color="#EF4444").move_to([0, safe_center_y, 0])
            self.play(FadeIn(err), run_time=0.8)
            return 0.8

        raw_img = ImageMobject(img_path)
        max_img_h = safe_height * 0.84
        max_img_w = 11.6
        if raw_img.width > max_img_w:
            raw_img.scale_to_fit_width(max_img_w)
        if raw_img.height > max_img_h:
            raw_img.scale_to_fit_height(max_img_h)

        # Sleek macOS/browser window frame around the screenshot
        bar_h = 0.36
        frame = RoundedRectangle(
            corner_radius=0.14,
            width=raw_img.width + 0.16,
            height=raw_img.height + bar_h + 0.12,
            color="#334155",
            fill_color="#1E293B",
            fill_opacity=1.0,
            stroke_width=2.2,
        )
        dots = VGroup(
            Dot(color="#EF4444", radius=0.06),
            Dot(color="#FACC15", radius=0.06),
            Dot(color="#22C55E", radius=0.06),
        ).arrange(RIGHT, buff=0.1)

        url_txt = Text(self.data.get("window_title", os.path.basename(img_path)), font="Monospace", font_size=13, color="#94A3B8")
        window_grp = VGroup(frame, dots, url_txt)
        window_grp.move_to([0, safe_center_y, 0])

        dots.move_to(frame.get_top() + DOWN * (bar_h / 2) + LEFT * (frame.width / 2 - 0.55))
        url_txt.move_to(frame.get_top() + DOWN * (bar_h / 2))
        raw_img.move_to(frame.get_bottom() + UP * (raw_img.height / 2 + 0.08))

        self.play(FadeIn(frame), FadeIn(dots), FadeIn(url_txt), FadeIn(raw_img, scale=0.96), run_time=1.2)
        t = 1.2

        # Optional glowing callout boxes over specific areas of the screenshot
        # Coordinates (x, y) are normalized from -1.0 to +1.0 relative to the screenshot center
        highlights = self.data.get("highlights", [])
        if highlights:
            step_budget = max(1.0, (available_time - t) / len(highlights))
            for hl in highlights:
                cx = raw_img.get_center()[0] + hl.get("x", 0.0) * (raw_img.width / 2.0)
                cy = raw_img.get_center()[1] + hl.get("y", 0.0) * (raw_img.height / 2.0)
                hw = hl.get("w", 0.35) * raw_img.width
                hh = hl.get("h", 0.18) * raw_img.height

                rect = RoundedRectangle(
                    corner_radius=0.08, width=hw, height=hh,
                    color="#FACC15", fill_color="#FACC15", fill_opacity=0.15, stroke_width=3.5
                ).move_to([cx, cy, 0])

                anims = [Create(rect)]
                if hl.get("label"):
                    lbl = Text(hl["label"], font_size=15, weight=BOLD, color="#0F172A")
                    pill = RoundedRectangle(
                        corner_radius=0.08, width=lbl.width + 0.28, height=lbl.height + 0.14,
                        color="#FACC15", fill_color="#FACC15", fill_opacity=1.0, stroke_width=0
                    )
                    lbl.move_to(pill.get_center())
                    badge = VGroup(pill, lbl).next_to(rect, UP if cy < raw_img.get_center()[1] else DOWN, buff=0.1)
                    anims.append(FadeIn(badge, scale=0.9))

                self.play(*anims, run_time=0.8)
                pause = min(1.5, max(0.3, step_budget - 0.8))
                self.wait(pause)
                t += 0.8 + pause

        return t
