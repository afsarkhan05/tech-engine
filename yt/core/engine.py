import json
import os
from manim import *

BG_COLOR = "#0F172A"
CARD_BG = "#1E293B"
BORDER_COLOR = "#334155"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"

PALETTE = {
    "blue": "#38BDF8",
    "green": "#22C55E",
    "red": "#EF4444",
    "amber": "#F59E0B",
    "purple": "#A855F7",
    "slate": "#475569",
}

class MasterScene(Scene):
    def construct(self):
        self.camera.background_color = BG_COLOR
        config_path = os.environ.get("SCENE_CONFIG", "build_temp/hydrated_scene.json")
        with open(config_path, "r") as f:
            self.cfg = json.load(f)

        self.add_subtle_grid()
        total_scenes = len(self.cfg["scenes"])

        for idx, scene_data in enumerate(self.cfg["scenes"]):
            self.render_dynamic_scene(scene_data, idx, total_scenes)
            if idx < total_scenes - 1:
                self.play(*[FadeOut(mob) for mob in self.mobjects if mob != self.grid], run_time=0.4)

        self.render_outro()

    def add_subtle_grid(self):
        self.grid = NumberPlane(
            x_range=[-8, 8, 1],
            y_range=[-5, 5, 1],
            background_line_style={
                "stroke_color": "#1E293B",
                "stroke_width": 1,
                "stroke_opacity": 0.45,
            },
            axis_config={"stroke_opacity": 0},
        )
        self.add(self.grid)

    def render_dynamic_scene(self, scene: dict, idx: int, total: int):
        # 1. Header & Progress Bar
        header = Text(scene.get("title", ""), font_size=26, color=TEXT_PRIMARY, weight=BOLD)
        header.to_edge(UP, buff=0.35).to_edge(LEFT, buff=0.6)

        progress_bg = Line(LEFT * 6.5, RIGHT * 6.5, color=BORDER_COLOR, stroke_width=4).to_edge(UP, buff=0.15)
        progress_fill = Line(
            LEFT * 6.5,
            LEFT * 6.5 + RIGHT * (13.0 * ((idx + 1) / total)),
            color=PALETTE["blue"],
            stroke_width=4,
            ).to_edge(UP, buff=0.15)
        self.play(FadeIn(header), Create(progress_bg), Create(progress_fill), run_time=0.35)

        # 2. Left Panel: Dynamic Code / Text Card (Driven entirely by JSON)
        has_code = bool(scene.get("code"))
        line_mobjects = VGroup()
        highlight_bar = None

        if has_code:
            code_panel = RoundedRectangle(corner_radius=0.15, width=5.9, height=5.4, fill_color=CARD_BG, fill_opacity=1, stroke_color=BORDER_COLOR)
            code_panel.move_to(LEFT * 3.45 + DOWN * 0.3)

            file_tab = Text(scene.get("code_title", "Snippet"), font_size=16, color=PALETTE["blue"], font="Monospace")
            file_tab.next_to(code_panel.get_top(), DOWN, buff=0.22).align_to(code_panel, LEFT).shift(RIGHT * 0.3)

            for i, line_str in enumerate(scene["code"]):
                color = PALETTE["amber"] if line_str.strip().startswith("@") else TEXT_PRIMARY
                txt = Text(f"{i+1:2d} | {line_str}", font_size=16, color=color, font="Monospace")
                line_mobjects.add(txt)
            line_mobjects.arrange(DOWN, aligned_edge=LEFT, buff=0.22)
            line_mobjects.next_to(file_tab, DOWN, buff=0.32).align_to(file_tab, LEFT)

            highlight_bar = RoundedRectangle(
                corner_radius=0.06, width=5.5, height=0.36,
                fill_color=PALETTE["blue"], fill_opacity=0.18, stroke_color=PALETTE["blue"], stroke_width=1.5
            ).set_opacity(0)

            self.play(FadeIn(code_panel), FadeIn(file_tab), FadeIn(line_mobjects), run_time=0.45)

        # 3. Right Stage (Or Full Canvas if no code): Starts 100% EMPTY
        stage_center = RIGHT * 3.25 + DOWN * 0.3 if has_code else DOWN * 0.3
        stage_width = 6.3 if has_code else 12.2
        stage_box = RoundedRectangle(corner_radius=0.15, width=stage_width, height=5.4, fill_color=CARD_BG, fill_opacity=0.35, stroke_color=BORDER_COLOR)
        stage_box.move_to(stage_center)
        self.play(FadeIn(stage_box), run_time=0.25)

        # Registry of dynamically spawned objects on the stage: {id: {"group": VGroup, "box": Mobject, "label": Mobject}}
        actors = {}

        # 4. Execute Beat-by-Beat Instructions
        for beat in scene.get("beats", []):
            dur = beat.get("duration", 3.0)
            anims = []

            # Optional code line highlight
            line_num = beat.get("highlight_line")
            if has_code and line_num and 1 <= line_num <= len(line_mobjects):
                target_line = line_mobjects[line_num - 1]
                highlight_bar.move_to(target_line.get_center()).align_to(code_panel, LEFT).shift(RIGHT * 0.2)
                highlight_bar.set_opacity(1)
                anims.append(Indicate(target_line, color=PALETTE["blue"], scale_factor=1.03))

            # Execute arbitrary list of stage operations for this beat
            for step in beat.get("steps", []):
                anims.extend(self.apply_step(step, actors, stage_center))

            if anims:
                anim_time = min(0.75, dur * 0.45)
                self.play(*anims, run_time=anim_time)
                self.wait(max(0.1, dur - anim_time))
            else:
                self.wait(dur)

    def apply_step(self, step: dict, actors: dict, stage_center):
        op = step.get("op")
        target_id = step.get("id")
        color = PALETTE.get(step.get("color", "blue"), PALETTE["blue"])

        if op == "spawn":
            # Dynamically creates a node/wrapper/pill at relative (x, y) inside the stage
            kind = step.get("kind", "box")
            w = step.get("width", 4.6)
            h = step.get("height", 0.9)
            rx, ry = step.get("pos", [0, 0])
            pos = stage_center + RIGHT * rx + UP * ry
            label_text = step.get("label", "")

            if kind == "wrapper":
                rect = RoundedRectangle(corner_radius=0.14, width=w, height=h, stroke_color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.08)
                rect.move_to(pos)
                lbl = Text(label_text, font_size=15, color=color, weight=BOLD).next_to(rect.get_top(), DOWN, buff=0.12)
            elif kind == "pill":
                rect = RoundedRectangle(corner_radius=0.22, width=w, height=h, stroke_width=0, fill_color=color, fill_opacity=0.95)
                rect.move_to(pos)
                lbl = Text(label_text, font_size=15, color=BG_COLOR, weight=BOLD).move_to(rect.get_center())
            else:  # standard "box" or "row"
                rect = RoundedRectangle(corner_radius=0.1, width=w, height=h, stroke_color=color, stroke_width=2, fill_color=BG_COLOR, fill_opacity=0.95)
                rect.move_to(pos)
                lbl = Text(label_text, font_size=15, color=TEXT_PRIMARY, font="Monospace").move_to(rect.get_center())

            grp = VGroup(rect, lbl)
            actors[target_id] = {"group": grp, "box": rect, "label": lbl, "kind": kind}
            return [FadeIn(grp, shift=UP * 0.15)]

        elif op == "update" and target_id in actors:
            actor = actors[target_id]
            new_text = step.get("label")
            anims = []
            if "color" in step:
                if actor["kind"] == "pill":
                    anims.append(actor["box"].animate.set_fill(color))
                else:
                    anims.append(actor["box"].animate.set_stroke(color, width=3))
            if new_text is not None:
                txt_color = BG_COLOR if actor["kind"] == "pill" else (color if actor["kind"] == "wrapper" else TEXT_PRIMARY)
                font = "Sans" if actor["kind"] in ("wrapper", "pill") else "Monospace"
                weight = BOLD if actor["kind"] in ("wrapper", "pill") else NORMAL
                new_lbl = Text(new_text, font_size=15, color=txt_color, font=font, weight=weight)
                if actor["kind"] == "wrapper":
                    new_lbl.next_to(actor["box"].get_top(), DOWN, buff=0.12)
                else:
                    new_lbl.move_to(actor["box"].get_center())
                anims.append(Transform(actor["label"], new_lbl))
            return anims

        elif op == "connect":
            src = actors.get(step.get("from"))
            dst = actors.get(step.get("to"))
            if src and dst:
                arrow = Arrow(src["box"].get_bottom(), dst["box"].get_top(), buff=0.08, color=color, stroke_width=3, max_tip_length_to_length_ratio=0.15)
                actors[target_id] = {"group": arrow, "box": arrow, "label": arrow, "kind": "arrow"}
                return [GrowArrow(arrow)]

        elif op == "pulse" and target_id in actors:
            return [Indicate(actors[target_id]["group"], color=color, scale_factor=1.05)]

        elif op == "remove" and target_id in actors:
            grp = actors.pop(target_id)["group"]
            return [FadeOut(grp, shift=LEFT * 0.3)]

        return []

    def render_outro(self):
        title = Text("Enjoyed this visual breakdown?", font_size=36, color=TEXT_PRIMARY, weight=BOLD)
        cta = Text("LIKE  •  SUBSCRIBE  •  SHARE", font_size=26, color=PALETTE["blue"], weight=BOLD).next_to(title, DOWN, buff=0.5)
        self.play(FadeIn(title, shift=UP * 0.2), FadeIn(cta, shift=UP * 0.2), run_time=0.7)
        self.wait(2.5)
