"""Manim scene that renders ONE scene of a project (selected via env vars).

build_video.py launches this once per scene. Layouts live in vidlib/layouts/*.py
and are looked up in a registry, so adding a layout never touches this file.

Animations are synchronised with the narration: every layout step calls
`scene.at(item, index, count)`, which waits until the word that the item is about
(its optional "cue" phrase) is spoken. Without a cue, items are spread across the
narration in order.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from manim import *  # noqa: E402

from vidlib import layouts, theme  # noqa: E402
from vidlib.widgets import label_text  # noqa: E402

BUILD_DIR = os.environ["VIDEO_BUILD_DIR"]
PROJECT_FILE = os.environ["VIDEO_PROJECT_FILE"]
SCENE_PAD = float(os.environ.get("SCENE_PAD", "0.6"))

with open(PROJECT_FILE) as f:
    PROJECT = json.load(f)
with open(os.path.join(BUILD_DIR, "timings.json")) as f:
    TIMINGS = json.load(f)

theme.load(PROJECT.get("theme", "light"))
FONT = theme.pick_font(PROJECT.get("font"))
layouts.load_all()
Text.set_default(font=FONT)

FRAME_W = 14.22


def _norm_words(text):
    return re.findall(r"[a-z0-9]+", str(text).lower())


class GenericScene(MovingCameraScene):
    def setup(self):
        super().setup()
        T = theme.cur
        self.camera.background_color = T.bg
        self.scene_idx = int(os.environ["SCENE_INDEX"])
        self.total_scenes = len(PROJECT["scenes"])
        self.data = PROJECT["scenes"][self.scene_idx - 1]
        timing = TIMINGS[f"scene_{self.scene_idx}"]
        self.audio_duration = timing["duration"]
        self.total_duration = self.audio_duration + SCENE_PAD
        self.flat_words = []  # [(normalised_word, start_seconds)]
        for tok in timing["tokens"]:
            for w in _norm_words(tok["w"]):
                self.flat_words.append((w, tok["s"]))

        grid = NumberPlane(
            x_range=[-8, 8, 1], y_range=[-5, 5, 1],
            background_line_style={"stroke_color": T.grid, "stroke_width": 1, "stroke_opacity": T.grid_opacity},
            axis_config={"stroke_opacity": 0},
        )
        self.add(grid)
        ratio = self.scene_idx / max(1, self.total_scenes)
        bg = Rectangle(width=FRAME_W, height=0.09, color=T.progress_bg, fill_color=T.progress_bg,
                       fill_opacity=1, stroke_width=0).to_edge(UP, buff=0)
        fg = Rectangle(width=FRAME_W * ratio, height=0.09, color=T.progress_fg, fill_color=T.progress_fg,
                       fill_opacity=1, stroke_width=0).align_to(bg, LEFT).to_edge(UP, buff=0)
        self.add(bg, fg)

    # ------------------------------------------------------------------ narration sync
    def cue_time(self, cue, index, count, lo=0.0, hi=1.0, lead=0.15):
        """Seconds (scene time) at which item `index` of `count` should start."""
        t = None
        if cue:
            phrase = _norm_words(cue)
            words = [w for w, _ in self.flat_words]
            for i in range(len(words) - len(phrase) + 1):
                if phrase and words[i:i + len(phrase)] == phrase:
                    t = self.flat_words[i][1]
                    break
            if t is None:
                print(f"[Warn] scene {self.scene_idx}: cue '{cue}' not found in narration; auto-timing")
        if t is None:
            if not self.flat_words:
                return 0.0
            frac = lo + (hi - lo) * (index + 0.3) / max(1, count)
            t = self.flat_words[min(len(self.flat_words) - 1, int(frac * len(self.flat_words)))][1]
        return max(0.0, t - lead)

    def sync(self, t):
        gap = t - self.time
        if gap > 0.04:
            self.wait(gap)

    def at(self, item, index, count, lo=0.05, hi=0.95):
        cue = item.get("cue") if isinstance(item, dict) else None
        self.sync(self.cue_time(cue, index, count, lo, hi))

    # ------------------------------------------------------------------ main
    def construct(self):
        T = theme.cur
        d = self.data
        layout_name = d.get("layout", "architecture")
        fn = layouts.REGISTRY.get(layout_name)
        if fn is None:
            raise ValueError(f"Unknown layout '{layout_name}'. Known: {sorted(layouts.REGISTRY)}")

        burn_subs = bool(PROJECT.get("subtitles", False))
        footer_margin = 0.95 if burn_subs else 0.3

        if layout_name in layouts.HEADERLESS:
            top_limit = 3.55
        else:
            header = label_text(d["title"], 34, weight=BOLD, width=46)
            header.to_edge(UP, buff=0.35)
            underline = Line(LEFT * 5.8, RIGHT * 5.8, color=T.panel_stroke, stroke_width=2)
            underline.next_to(header, DOWN, buff=0.15)
            header_group = VGroup(header, underline)
            self.play(FadeIn(header_group, shift=DOWN * 0.15), run_time=0.8)
            top_limit = header_group.get_bottom()[1] - 0.3

        footer_mob = None
        if d.get("footer"):
            ft_txt = label_text(d["footer"], 20, color=T.footer_text, weight=BOLD, width=64)
            ft_bg = RoundedRectangle(
                corner_radius=0.12, width=ft_txt.width + 0.5, height=ft_txt.height + 0.22,
                color=T.footer_stroke, fill_color=T.footer_fill, fill_opacity=1.0, stroke_width=1.5,
            )
            ft_txt.move_to(ft_bg.get_center())
            footer_mob = VGroup(ft_bg, ft_txt).to_edge(DOWN, buff=footer_margin)

        bottom_limit = (footer_mob.get_top()[1] + 0.3) if footer_mob else (-3.55 + (footer_margin - 0.3))
        safe_height = max(3.4, top_limit - bottom_limit)
        safe_cy = (top_limit + bottom_limit) / 2.0

        fn(self, d, safe_height, safe_cy)

        if footer_mob:
            self.sync(self.cue_time(d.get("footer_cue"), 7, 10, lo=0.0, hi=1.0, lead=0.1)
                      if d.get("footer_cue") else self._late_time())
            self.play(FadeIn(footer_mob, shift=UP * 0.15), run_time=0.7)
        self.wait(max(SCENE_PAD, self.total_duration - self.time))

    def _late_time(self):
        if not self.flat_words:
            return 0.0
        return self.flat_words[int(0.72 * (len(self.flat_words) - 1))][1]
