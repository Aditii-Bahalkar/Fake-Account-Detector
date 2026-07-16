"""
Color palette and fonts.

Deliberately steers away from the generic "dark navy + purple gradient"
AI-app look. Instead this uses an ink/slate base with a warm amber
primary accent (the "investigator" color - think evidence folders,
warning tape) and a cool teal secondary accent for data/graphs, so
charts and status colors stay visually distinct from the brand color.
"""

COLORS = {
    # Base surfaces - warm-neutral charcoal instead of blue-black
    "bg": "#14120f",
    "bg_alt": "#1a1815",
    "surface": "#211e19",
    "surface_light": "#2b2721",
    "surface_hover": "#332e27",

    # Brand accent - amber/copper (not purple)
    "primary": "#e0a339",
    "primary_hover": "#c78d2b",
    "primary_soft": "#3a2f1a",

    # Secondary accent - teal, used for charts/data so they read as
    # distinct from "brand chrome"
    "accent": "#2ea3a3",
    "accent_hover": "#248989",
    "accent_soft": "#16302f",

    # Text
    "text": "#f2ece0",
    "text_muted": "#a89e8c",
    "text_dim": "#756c5d",

    # Status colors
    "danger": "#e0503f",
    "danger_hover": "#c8432f",
    "danger_bg": "#3a2018",
    "warning": "#e0a339",
    "warning_bg": "#3a2f1a",
    "success": "#4fa571",
    "success_bg": "#1c3327",
    "blocked": "#8f8f96",
    "blocked_bg": "#28262c",

    "border": "#38332b",
}

FONT_FAMILY = "Segoe UI"

FONTS = {
    "display": (FONT_FAMILY, 30, "bold"),
    "title": (FONT_FAMILY, 20, "bold"),
    "heading": (FONT_FAMILY, 16, "bold"),
    "subheading": (FONT_FAMILY, 13),
    "label": (FONT_FAMILY, 12),
    "body": (FONT_FAMILY, 13),
    "stat_value": (FONT_FAMILY, 26, "bold"),
    "stat_label": (FONT_FAMILY, 11),
    "button": (FONT_FAMILY, 13, "bold"),
    "tagline": (FONT_FAMILY, 14),
}

# Matplotlib-facing palette (charts use the same colors so they don't
# clash with the rest of the UI)
CHART_COLORS = {
    "fake": COLORS["danger"],
    "real": COLORS["accent"],
    "flagged": COLORS["warning"],
    "blocked": COLORS["blocked"],
    "grid": COLORS["border"],
    "text": COLORS["text_muted"],
    "bg": COLORS["surface"],
}
