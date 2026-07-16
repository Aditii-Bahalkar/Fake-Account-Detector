"""
Fake Account Detector - Desktop App
Run with: python main.py (from the desktop_app/ folder)

Requires the Flask backend to be running at http://127.0.0.1:5000
(cd ../backend && python run.py)
"""

import customtkinter as ctk
from theme import COLORS, FONTS
from pages.home_page import HomePage
from pages.analyze_page import AnalyzePage
from pages.dashboard_page import DashboardPage

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")  # base theme; overridden by our own COLORS everywhere


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Fake Account Detector")
        self.geometry("1040x800")
        self.configure(fg_color=COLORS["bg"])
        self.minsize(820, 640)

        self._build_navbar()
        self._build_tabs()

    def _build_navbar(self):
        navbar = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=0, height=64)
        navbar.pack(fill="x", side="top")
        navbar.pack_propagate(False)

        brand = ctk.CTkFrame(navbar, fg_color="transparent")
        brand.pack(side="left", padx=24)
        ctk.CTkLabel(
            brand, text="🕵️", font=(FONTS["title"][0], 22),
        ).pack(side="left", padx=(0, 8))
        text_col = ctk.CTkFrame(brand, fg_color="transparent")
        text_col.pack(side="left")
        ctk.CTkLabel(
            text_col, text="Fake Account Detector", font=FONTS["title"],
            text_color=COLORS["text"], anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_col, text="AI-assisted profile investigation", font=FONTS["stat_label"],
            text_color=COLORS["text_muted"], anchor="w",
        ).pack(anchor="w")

        home_btn = ctk.CTkButton(
            navbar, text="🏠 Home", width=90, height=32, fg_color="transparent",
            hover_color=COLORS["surface_hover"], border_width=1, border_color=COLORS["border"],
            text_color=COLORS["text_muted"], corner_radius=8, command=self._go_home,
        )
        home_btn.pack(side="right", padx=24)

    def _build_tabs(self):
        self.tabview = ctk.CTkTabview(
            self, fg_color=COLORS["bg"], corner_radius=10,
        )
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)

        # Style the segmented button (tab strip) to match the theme. Different
        # customtkinter versions accept slightly different keyword names here,
        # so each is applied individually and any that aren't supported by
        # the installed version are silently skipped instead of crashing.
        style_kwargs = {
            "fg_color": COLORS["surface"],
            "selected_color": COLORS["primary"],
            "selected_hover_color": COLORS["primary_hover"],
            "unselected_color": COLORS["surface"],
            "unselected_hover_color": COLORS["surface_hover"],
            "text_color": COLORS["text_muted"],
        }
        for key, value in style_kwargs.items():
            try:
                self.tabview._segmented_button.configure(**{key: value})
            except Exception:
                pass

        home_tab = self.tabview.add("Home")
        analyze_tab = self.tabview.add("Analyze Account")
        dashboard_tab = self.tabview.add("Dashboard")

        self.home_page = HomePage(
            home_tab,
            on_start=lambda: self._switch_to("Analyze Account"),
            on_dashboard=lambda: self._switch_to("Dashboard"),
        )
        self.home_page.pack(fill="both", expand=True)

        self.analyze_page = AnalyzePage(analyze_tab)
        self.analyze_page.pack(fill="both", expand=True)

        self.dashboard_page = DashboardPage(dashboard_tab)
        self.dashboard_page.pack(fill="both", expand=True)

        self.tabview.configure(command=self._on_tab_change)

    def _switch_to(self, tab_name):
        self.tabview.set(tab_name)
        self._on_tab_change()

    def _go_home(self):
        self.tabview.set("Home")

    def _on_tab_change(self):
        if self.tabview.get() == "Dashboard":
            self.dashboard_page.refresh()


if __name__ == "__main__":
    app = App()
    app.mainloop()
