from manim import *

from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text


@layout("stats")
def stats(sc, d, H, cy):
    """Big-number cards. Optional "before" shows a struck-through old value that morphs into the new one."""
    T = theme.cur
    items = d.get("stats", [])
    if not items:
        return
    n = len(items)
    card_w = min(4.2, 11.8 / n - 0.3)
    cards, reveals, built = VGroup(), [], []
    for it in items:
        style = theme.pal(it.get("color", "blue"))
        value = label_text(it["value"], 58, color=style["stroke"], weight=BOLD)
        value.scale_to_fit_width(min(value.width, card_w - 0.6))
        label = label_text(it.get("label", ""), 23, color=T.text, width=max(14, int(card_w * 4.2)))
        stack = VGroup(value, label).arrange(DOWN, buff=0.3)
        if it.get("delta"):
            good = not str(it["delta"]).startswith("+") or it.get("delta_good", False)
            dc = T.good if good else T.bad
            dt = label_text(str(it["delta"]), 18, color=T.on_badge, weight=BOLD)
            pill = RoundedRectangle(corner_radius=0.16, width=dt.width + 0.4, height=dt.height + 0.22,
                                    color=dc, fill_color=dc, fill_opacity=1, stroke_width=0)
            dt.move_to(pill.get_center())
            stack.add(VGroup(pill, dt))
            stack.arrange(DOWN, buff=0.3)
        built.append((style, stack, value, it))
    card_h = max(3.4, max(s.height for _, s, _, _ in built) + 0.9)
    for style, stack, value, it in built:
        box = RoundedRectangle(corner_radius=0.2, width=card_w, height=card_h,
                               color=style["stroke"], fill_color=style["fill"], fill_opacity=1, stroke_width=3)
        stack.move_to(box.get_center())
        cards.add(VGroup(box, stack))
        reveals.append((value, it))
    cards.arrange(RIGHT, buff=0.35)
    fit_to_safe_zone(cards, H * 0.8, cy, max_width=12.6)

    for i, (card, (value, it)) in enumerate(zip(cards, reveals)):
        sc.at(it, i, n, lo=0.0, hi=0.9)
        if it.get("before"):
            old = label_text(it["before"], 58, color=T.bad, weight=BOLD)
            old.scale_to_fit_width(min(old.width, card_w - 0.6)).move_to(value.get_center())
            target = value.copy()
            value.set_opacity(0)
            sc.play(FadeIn(card, scale=0.92), run_time=0.5)
            sc.add(old)
            strike = Line(old.get_left() + LEFT * 0.1, old.get_right() + RIGHT * 0.1, color=T.bad, stroke_width=5)
            sc.play(Create(strike), run_time=0.35)
            sc.play(FadeOut(strike), Transform(old, target.set_opacity(1)), run_time=0.6)
            sc.remove(old)
            value.set_opacity(1)
        else:
            sc.play(FadeIn(card, scale=0.92), run_time=0.6)
