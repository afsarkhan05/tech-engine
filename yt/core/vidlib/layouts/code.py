from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone


@layout("code")
def code(sc, d, H, cy):
    T = theme.cur
    lines = d.get("code_lines", [])
    if not lines:
        return
    highlights = d.get("highlights", [])
    snippet = "\n".join(lines)
    block = Code(
        code_string=snippet,
        language=d.get("language", "java"),
        formatter_style=T.code_style,
        background="rectangle",
        add_line_numbers=True,
        background_config={"stroke_color": T.panel_stroke, "stroke_width": 2.5, "corner_radius": 0.16,
                           "fill_color": T.code_bg, "buff": 0.35},
        paragraph_config={"font": "Monospace", "font_size": 22, "line_spacing": 0.9},
    )
    grow = min(1.45, 11.6 / block.width, (H * 0.9) / block.height)
    if grow > 1:
        block.scale(grow)
    fit_to_safe_zone(block, H * 0.9, cy, max_width=12.6)
    code_lines = block.code_lines
    line_nums = block.line_numbers

    sc.play(FadeIn(block.background), run_time=0.5)
    if highlights:
        sc.play(FadeIn(code_lines), FadeIn(line_nums), run_time=0.7)
        marker = None
        for i, hl in enumerate(highlights):
            sc.at(hl, i, len(highlights), lo=0.1, hi=0.97)
            idxs = [n - 1 for n in hl.get("lines", []) if 0 < n <= len(code_lines)]
            if not idxs:
                continue
            target = VGroup(*[code_lines[n] for n in idxs])
            rect = SurroundingRectangle(target, color=T.hi, buff=0.08, corner_radius=0.06, stroke_width=3)
            dim = [code_lines[n] for n in range(len(code_lines)) if n not in idxs]
            if marker is None:
                sc.play(Create(rect), *[m.animate.set_opacity(0.35) for m in dim],
                        *[m.animate.set_opacity(1) for m in target], run_time=0.5)
            else:
                sc.play(Transform(marker, rect), *[m.animate.set_opacity(0.35) for m in dim],
                        *[m.animate.set_opacity(1) for m in target], run_time=0.5)
                rect = marker
            marker = rect
    else:
        sc.add(line_nums)
        line_nums.set_opacity(0.0)
        sc.play(line_nums.animate.set_opacity(0.6), run_time=0.3)
        for i, line in enumerate(code_lines):
            sc.at({}, i, len(code_lines), lo=0.0, hi=0.92)
            sc.play(Write(line), run_time=0.6)
