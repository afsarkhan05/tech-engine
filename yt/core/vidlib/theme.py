"""Visual themes. `light` is the ByteByteGo-style default, `dark` is the legacy look."""

_DARK_PALETTE = {
    "blue":   {"fill": "#172554", "stroke": "#3B82F6", "badge": "#2563EB"},
    "green":  {"fill": "#052E16", "stroke": "#22C55E", "badge": "#16A34A"},
    "red":    {"fill": "#450A0A", "stroke": "#EF4444", "badge": "#DC2626"},
    "orange": {"fill": "#431407", "stroke": "#F97316", "badge": "#EA580C"},
    "purple": {"fill": "#2E1065", "stroke": "#A855F7", "badge": "#9333EA"},
    "teal":   {"fill": "#042F2E", "stroke": "#14B8A6", "badge": "#0D9488"},
    "yellow": {"fill": "#422006", "stroke": "#EAB308", "badge": "#CA8A04"},
    "gray":   {"fill": "#1E293B", "stroke": "#94A3B8", "badge": "#475569"},
}

_LIGHT_PALETTE = {
    "blue":   {"fill": "#DBEAFE", "stroke": "#2563EB", "badge": "#2563EB"},
    "green":  {"fill": "#DCFCE7", "stroke": "#16A34A", "badge": "#16A34A"},
    "red":    {"fill": "#FEE2E2", "stroke": "#DC2626", "badge": "#DC2626"},
    "orange": {"fill": "#FFEDD5", "stroke": "#EA580C", "badge": "#EA580C"},
    "purple": {"fill": "#EDE9FE", "stroke": "#7C3AED", "badge": "#7C3AED"},
    "teal":   {"fill": "#CCFBF1", "stroke": "#0D9488", "badge": "#0D9488"},
    "yellow": {"fill": "#FEF3C7", "stroke": "#D97706", "badge": "#D97706"},
    "gray":   {"fill": "#F1F5F9", "stroke": "#64748B", "badge": "#64748B"},
}

COLOR_NAMES = tuple(_DARK_PALETTE.keys())

THEMES = {
    "dark": dict(
        bg="#0B1120", grid="#1E293B", grid_opacity=0.45,
        text="#F8FAFC", muted="#94A3B8", on_badge="#FFFFFF",
        panel="#0F172A", panel_stroke="#334155", card="#1E293B", card_stroke="#334155",
        accent="#38BDF8", hi="#FACC15", good="#4ADE80", bad="#EF4444",
        footer_fill="#172554", footer_stroke="#1D4ED8", footer_text="#93C5FD",
        shadow="#020617", shadow_opacity=0.6, label_bg="#0F172A",
        progress_bg="#1E293B", progress_fg="#38BDF8",
        code_style="monokai", code_bg="#0F172A", palette=_DARK_PALETTE,
    ),
    "light": dict(
        bg="#FFFFFF", grid="#E8EEF6", grid_opacity=0.8,
        text="#0F172A", muted="#64748B", on_badge="#FFFFFF",
        panel="#F8FAFC", panel_stroke="#CBD5E1", card="#F1F5F9", card_stroke="#CBD5E1",
        accent="#2563EB", hi="#F59E0B", good="#16A34A", bad="#DC2626",
        footer_fill="#EFF6FF", footer_stroke="#2563EB", footer_text="#1E3A8A",
        shadow="#94A3B8", shadow_opacity=0.35, label_bg="#FFFFFF",
        progress_bg="#E2E8F0", progress_fg="#2563EB",
        code_style="monokai", code_bg="#0F172A", palette=_LIGHT_PALETTE,
    ),
}


FONT_PREFERENCE = ["Inter", "Helvetica Neue", "Segoe UI", "Roboto", "Open Sans", "DejaVu Sans",
                   "Liberation Sans", "Arial"]


def pick_font(preferred=None):
    """First installed font from the preference list (Pango falls back to a serif otherwise)."""
    try:
        import manimpango
        installed = set(manimpango.list_fonts())
    except Exception:  # noqa: BLE001
        return preferred or "DejaVu Sans"
    for f in ([preferred] if preferred else []) + FONT_PREFERENCE:
        if f in installed:
            return f
    return preferred or "DejaVu Sans"


class _Theme:
    pass


cur = _Theme()


def load(name="light"):
    data = THEMES.get(name, THEMES["light"])
    cur.__dict__.update(data)
    cur.name = name if name in THEMES else "light"
    return cur


def pal(color_name):
    return cur.palette.get(str(color_name).lower(), cur.palette["blue"])


load("light")
