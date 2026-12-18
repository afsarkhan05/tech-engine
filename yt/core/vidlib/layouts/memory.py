from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text, pulse_play


@layout("memory")
def memory(sc, d, H, cy):
    T = theme.cur
    stack_items, heap_items = d.get("stack", []), d.get("heap", [])
    pointers, actions = d.get("pointers", []), d.get("actions", [])
    blue, green = theme.pal("blue"), theme.pal("green")

    stack_box = RoundedRectangle(corner_radius=0.16, width=4.4, height=4.4, color=blue["stroke"],
                                 fill_color=T.panel, fill_opacity=0.95, stroke_width=2.5)
    stack_title = Text("THREAD STACK (LIFO)", font_size=18, weight=BOLD, color=blue["stroke"]).next_to(stack_box, UP, buff=0.15)
    heap_box = RoundedRectangle(corner_radius=0.16, width=6.4, height=4.4, color=green["stroke"],
                                fill_color=T.panel, fill_opacity=0.95, stroke_width=2.5)
    heap_title = Text("JVM / PROCESS HEAP (RAM)", font_size=18, weight=BOLD, color=green["stroke"]).next_to(heap_box, UP, buff=0.15)
    containers = VGroup(VGroup(stack_box, stack_title), VGroup(heap_box, heap_title)).arrange(RIGHT, buff=1.2)
    fit_to_safe_zone(containers, H * 0.92, cy, max_width=12.6, grow=1.25)
    sc.play(FadeIn(containers), run_time=0.8)

    stack_mobs, heap_mobs, pointer_mobs = {}, {}, {}
    stack_group = VGroup()
    for s in stack_items:
        style = theme.pal(s.get("color", "blue"))
        addr = Text(s.get("addr", "0x7FF0"), font="Monospace", font_size=13, color=T.muted)
        lbl = Text(f"{s['name']} = {s.get('value', '')}", font="Monospace", font_size=15, weight=BOLD, color=T.text)
        row = VGroup(addr, lbl).arrange(RIGHT, buff=0.22)
        cell = RoundedRectangle(corner_radius=0.1, width=3.9, height=0.68, color=style["stroke"],
                                fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.0)
        row.move_to(cell.get_center())
        stack_mobs[s["id"]] = VGroup(cell, row)
        stack_group.add(stack_mobs[s["id"]])
    if len(stack_group):
        stack_group.arrange(UP, buff=0.16).move_to(stack_box.get_bottom() + UP * (stack_group.height / 2 + 0.25))

    heap_group = VGroup()
    for h in heap_items:
        style = theme.pal(h.get("color", "green"))
        addr = Text(h.get("addr", "0x10A4"), font="Monospace", font_size=13, weight=BOLD, color=theme.pal("yellow")["stroke"])
        lbl = label_text(h["label"], 16, weight=BOLD, width=18)
        sub = label_text(h.get("sublabel", ""), 13, color=T.muted, width=22)
        content = VGroup(addr, lbl, sub).arrange(DOWN, buff=0.06)
        cell = RoundedRectangle(corner_radius=0.12, width=2.85, height=max(1.15, content.height + 0.35),
                                color=style["stroke"], fill_color=style["fill"], fill_opacity=1.0, stroke_width=2.2)
        content.move_to(cell.get_center())
        heap_mobs[h["id"]] = VGroup(cell, content)
        heap_group.add(heap_mobs[h["id"]])
    if len(heap_group):
        heap_group.arrange_in_grid(cols=2, buff=0.28).move_to(heap_box.get_center())

    for s in stack_items:
        sc.play(FadeIn(stack_mobs[s["id"]], shift=DOWN * 0.35), run_time=0.45)
    for h in heap_items:
        sc.play(FadeIn(heap_mobs[h["id"]], scale=0.88), run_time=0.45)

    steps = [("ptr", p) for p in pointers] + [("act", a) for a in actions]
    for i, (kind, item) in enumerate(steps):
        sc.at(item, i, len(steps), lo=0.25, hi=0.97)
        if kind == "ptr":
            src, dst = stack_mobs[item["from"]], heap_mobs[item["to"]]
            arrow = CurvedArrow(src.get_right(), dst.get_left(), angle=item.get("curve", -0.15),
                                color=T.hi, stroke_width=3.0)
            pointer_mobs[f"{item['from']}->{item['to']}"] = arrow
            pulse_play(sc, dst, Create(arrow), run_time=0.7)
            continue
        op, target = item.get("op"), item.get("target")
        if op == "pop_stack":
            mob = stack_mobs[target]
            badge = Text("POP!", font_size=16, weight=BOLD, color=T.bad).next_to(mob, RIGHT, buff=0.1)
            pulse_play(sc, mob, FadeIn(badge), run_time=0.45, color=T.bad)
            anims = [FadeOut(mob, shift=UP * 0.5), FadeOut(badge)]
            for pid, arr in list(pointer_mobs.items()):
                if pid.startswith(f"{target}->"):
                    anims.append(FadeOut(arr))
                    del pointer_mobs[pid]
            sc.play(*anims, run_time=0.6)
        elif op == "gc_sweep":
            mob = heap_mobs[target]
            tag = Text("GC FREED", font_size=15, weight=BOLD, color=T.bad).move_to(mob.get_center())
            sc.play(mob.animate.set_opacity(0.35), FadeIn(tag), run_time=0.5)
            sc.play(FadeOut(mob, scale=0.8), FadeOut(tag), run_time=0.6)
        elif op == "highlight":
            mob = stack_mobs.get(target) or heap_mobs.get(target)
            if mob:
                pulse_play(sc, mob, run_time=0.7, color=T.accent)
