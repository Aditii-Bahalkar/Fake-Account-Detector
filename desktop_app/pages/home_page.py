"""
Home page - the app's landing screen. Introduces the tool, shows a
quick "what it does" overview, and hands off to the Analyzer /
Dashboard via a callback given by main.py.
"""

import customtkinter as ctk
from theme import COLORS, FONTS


class FeatureChip(ctk.CTkFrame):
    def __init__(self, master, icon, title, desc, **kwargs):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=18, pady=16)

        ctk.CTkLabel(inner, text=icon, font=(FONTS["title"][0], 26)).pack(anchor="w")
        ctk.CTkLabel(inner, text=title, font=FONTS["heading"], text_color=COLORS["text"],
                     anchor="w").pack(fill="x", pady=(8, 4))
        ctk.CTkLabel(inner, text=desc, font=FONTS["subheading"], text_color=COLORS["text_muted"],
                     anchor="w", justify="left", wraplength=220).pack(fill="x")


class HomePage(ctk.CTkFrame):
    def __init__(self, master, on_start, on_dashboard, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_start = on_start
        self.on_dashboard = on_dashboard
        self._build_ui()

    def _build_ui(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        # ---- Hero ----
        hero = ctk.CTkFrame(scroll, fg_color=COLORS["surface"], corner_radius=18)
        hero.pack(fill="x", padx=24, pady=(24, 16))

        hero_inner = ctk.CTkFrame(hero, fg_color="transparent")
        hero_inner.pack(fill="x", padx=36, pady=36)

        badge = ctk.CTkLabel(
            hero_inner, text="ML-POWERED  •  INSTAGRAM & TWITTER/X", font=FONTS["stat_label"],
            text_color=COLORS["primary"], fg_color=COLORS["primary_soft"],
            corner_radius=20, height=26,
        )
        badge.pack(anchor="w", ipadx=10)

        ctk.CTkLabel(
            hero_inner, text="🕵️ Fake Account Detector", font=FONTS["display"],
            text_color=COLORS["text"], anchor="w",
        ).pack(fill="x", pady=(14, 6))

        ctk.CTkLabel(
            hero_inner,
            text="An investigative tool that examines a social media profile's details and "
                 "behavior, scores how likely it is to be fake or spam, and can auto-flag "
                 "or block accounts that cross the risk threshold — backed by models trained "
                 "on real, published bot-detection research datasets.",
            font=FONTS["tagline"], text_color=COLORS["text_muted"], anchor="w",
            justify="left", wraplength=680,
        ).pack(fill="x", pady=(0, 22))

        btn_row = ctk.CTkFrame(hero_inner, fg_color="transparent")
        btn_row.pack(anchor="w")

        start_btn = ctk.CTkButton(
            btn_row, text="🔍  Investigate an Account", font=FONTS["button"],
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            text_color=COLORS["bg"], corner_radius=10, height=46, width=230,
            command=self.on_start,
        )
        start_btn.pack(side="left", padx=(0, 12))

        dash_btn = ctk.CTkButton(
            btn_row, text="📊  View Dashboard", font=FONTS["button"],
            fg_color="transparent", hover_color=COLORS["surface_hover"],
            border_width=1, border_color=COLORS["border"], text_color=COLORS["text"],
            corner_radius=10, height=46, width=200,
            command=self.on_dashboard,
        )
        dash_btn.pack(side="left")

        # ---- Feature grid ----
        ctk.CTkLabel(scroll, text="What it does", font=FONTS["heading"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", padx=28, pady=(8, 12))

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.pack(fill="x", padx=24, pady=(0, 12))
        for i in range(4):
            grid.grid_columnconfigure(i, weight=1, uniform="feat")

        features = [
            ("🪪", "Profile Analysis", "Checks profile picture, username pattern, bio, and account age for red flags."),
            ("📊", "Behavior Tracking", "Watches posting frequency, link sharing, duplicate content and spam keywords."),
            ("🚦", "Risk Scoring", "Blends model confidence with rule-based signals into one 0-100 risk score."),
            ("🚫", "Auto Flag & Block", "High-risk accounts are automatically flagged, and the riskiest are auto-blocked."),
        ]
        for i, (icon, title, desc) in enumerate(features):
            chip = FeatureChip(grid, icon, title, desc)
            chip.grid(row=0, column=i, sticky="nsew", padx=6)

        # ---- Secondary row: report + charts ----
        grid2 = ctk.CTkFrame(scroll, fg_color="transparent")
        grid2.pack(fill="x", padx=24, pady=(12, 24))
        for i in range(3):
            grid2.grid_columnconfigure(i, weight=1, uniform="feat2")

        features2 = [
            ("📈", "Visual Reports", "Verdict donuts, risk gauges and a confusion-matrix heatmap make results easy to read."),
            ("🧾", "PDF Reports", "Download a full investigation report for any analyzed account as a PDF."),
            ("🗂️", "Case Dashboard", "Every analyzed account is logged and searchable, with model performance stats."),
        ]
        for i, (icon, title, desc) in enumerate(features2):
            chip = FeatureChip(grid2, icon, title, desc)
            chip.grid(row=0, column=i, sticky="nsew", padx=6)

        footer = ctk.CTkLabel(
            scroll, text="Make sure the backend server is running at http://127.0.0.1:5000 before analyzing.",
            font=FONTS["stat_label"], text_color=COLORS["text_dim"],
        )
        footer.pack(pady=(0, 20))
