"""
Dashboard page - mirrors frontend/dashboard.html + js/dashboard.js

Now includes Risk / Status / Reasons columns in the accounts table, plus a
Model Performance section (accuracy, precision, recall, F1, ROC-AUC,
confusion matrix, and feature importance) for the ML examiner to review.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from theme import COLORS, FONTS
from api_client import (
    fetch_accounts, fetch_dashboard_stats, fetch_model_metrics,
    block_account, unblock_account, APIError,
)
from widgets.charts import DistributionPie, ConfusionMatrixHeatmap

PAD_X = 20
PAD_Y = 10


class StatCard(ctk.CTkFrame):
    def __init__(self, master, label_text, value_color=None, **kwargs):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=12, **kwargs)
        self.value_label = ctk.CTkLabel(
            self, text="-", font=FONTS["stat_value"],
            text_color=value_color or COLORS["text"],
        )
        self.value_label.pack(pady=(16, 2))
        ctk.CTkLabel(
            self, text=label_text, font=FONTS["stat_label"],
            text_color=COLORS["text_muted"],
        ).pack(pady=(0, 14))

    def set_value(self, value):
        self.value_label.configure(text=str(value))


class MetricTile(ctk.CTkFrame):
    """Small tile for one model performance number (Accuracy, Precision, ...)."""

    def __init__(self, master, label_text, **kwargs):
        super().__init__(master, fg_color=COLORS["surface"], corner_radius=10, **kwargs)
        self.value_label = ctk.CTkLabel(self, text="-", font=(FONTS["stat_value"][0], 20, "bold"),
                                         text_color=COLORS["text"])
        self.value_label.pack(pady=(12, 0))
        ctk.CTkLabel(self, text=label_text, font=FONTS["stat_label"],
                     text_color=COLORS["text_muted"]).pack(pady=(0, 10))

    def set_value(self, value):
        self.value_label.configure(text=str(value))


class FeatureImportanceBar(ctk.CTkFrame):
    """One 'feature_name ████████░░ 0.27' row."""

    def __init__(self, master, name, importance, max_importance, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        ctk.CTkLabel(self, text=name.replace("_", " "), font=FONTS["label"],
                     text_color=COLORS["text_muted"], width=170, anchor="w").pack(side="left")
        bar = ctk.CTkProgressBar(self, height=12, corner_radius=6,
                                  fg_color=COLORS["surface"], progress_color=COLORS["primary"])
        bar.set(importance / max_importance if max_importance else 0)
        bar.pack(side="left", fill="x", expand=True, padx=8)
        ctk.CTkLabel(self, text=f"{importance:.3f}", font=FONTS["label"],
                     text_color=COLORS["text"], width=50, anchor="e").pack(side="left")


class ConfusionMatrixTable(ctk.CTkFrame):
    """Small 2x2 confusion matrix rendered as a grid."""

    def __init__(self, master, matrix, labels, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        # header row
        ctk.CTkLabel(self, text="", width=110).grid(row=0, column=0)
        for j, lbl in enumerate(labels):
            ctk.CTkLabel(self, text=f"Predicted\n{lbl}", font=FONTS["stat_label"],
                         text_color=COLORS["text_muted"], justify="center").grid(row=0, column=j + 1, padx=6, pady=4)
        for i, row in enumerate(matrix):
            ctk.CTkLabel(self, text=f"Actual\n{labels[i]}", font=FONTS["stat_label"],
                         text_color=COLORS["text_muted"], justify="center").grid(row=i + 1, column=0, padx=6, pady=4)
            for j, val in enumerate(row):
                is_diagonal = (i == j)
                cell = ctk.CTkFrame(self, fg_color=COLORS["success_bg"] if is_diagonal else COLORS["danger_bg"],
                                     corner_radius=8, width=70, height=48)
                cell.grid(row=i + 1, column=j + 1, padx=6, pady=4)
                cell.grid_propagate(False)
                ctk.CTkLabel(cell, text=str(val), font=FONTS["heading"],
                             text_color=COLORS["success"] if is_diagonal else COLORS["danger"]).place(relx=0.5, rely=0.5, anchor="center")


class DashboardPage(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build_ui()

    def _build_ui(self):
        outer_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        outer_scroll.pack(fill="both", expand=True)
        self._outer_scroll = outer_scroll

        # ---- Stats row ----
        stats_row = ctk.CTkFrame(outer_scroll, fg_color="transparent")
        stats_row.pack(fill="x", padx=PAD_X, pady=(PAD_Y, 0))
        for i in range(5):
            stats_row.grid_columnconfigure(i, weight=1, uniform="stat")

        self.total_card = StatCard(stats_row, "Total Analyzed")
        self.total_card.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.flagged_card = StatCard(stats_row, "Flagged Accounts", value_color=COLORS["warning"])
        self.flagged_card.grid(row=0, column=1, sticky="ew", padx=6)
        self.blocked_card = StatCard(stats_row, "Blocked Accounts", value_color=COLORS["danger"])
        self.blocked_card.grid(row=0, column=2, sticky="ew", padx=6)
        self.fake_card = StatCard(stats_row, "Predicted Fake", value_color=COLORS["danger"])
        self.fake_card.grid(row=0, column=3, sticky="ew", padx=6)
        self.real_card = StatCard(stats_row, "Predicted Real", value_color=COLORS["accent"])
        self.real_card.grid(row=0, column=4, sticky="ew", padx=(6, 0))

        # ---- Distribution chart ----
        chart_card = ctk.CTkFrame(outer_scroll, fg_color=COLORS["surface"], corner_radius=14)
        chart_card.pack(fill="x", padx=PAD_X, pady=PAD_Y)
        ctk.CTkLabel(chart_card, text="📊 Detection Overview", font=FONTS["heading"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", padx=20, pady=(16, 4), anchor="w")
        self.distribution_pie = DistributionPie(chart_card, fake_count=0, real_count=0, fg_color="transparent")
        self.distribution_pie.pack(fill="x", padx=20, pady=(0, 16))

        # ---- Table card ----
        card = ctk.CTkFrame(outer_scroll, fg_color=COLORS["surface"], corner_radius=14)
        card.pack(fill="both", expand=True, padx=PAD_X, pady=PAD_Y)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 10))
        ctk.CTkLabel(header, text="All Analyzed Accounts", font=FONTS["heading"],
                     text_color=COLORS["text"]).pack(side="left")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        self.platform_var = ctk.StringVar(value="All Platforms")
        platform_menu = ctk.CTkOptionMenu(
            controls, values=["All Platforms", "Instagram", "Twitter / X"],
            variable=self.platform_var, command=lambda _v: self.refresh(),
            fg_color=COLORS["surface_light"], button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"], text_color=COLORS["text"],
            width=140, corner_radius=8,
        )
        platform_menu.pack(side="left", padx=(0, 10))

        self.flagged_only_var = ctk.BooleanVar(value=False)
        flagged_check = ctk.CTkCheckBox(
            controls, text="Show flagged only", variable=self.flagged_only_var,
            command=self.refresh, text_color=COLORS["text_muted"],
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            font=FONTS["subheading"],
        )
        flagged_check.pack(side="left", padx=(0, 10))

        refresh_btn = ctk.CTkButton(
            controls, text="Refresh", width=80, fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"], corner_radius=8,
            command=self.refresh,
        )
        refresh_btn.pack(side="left", padx=(0, 10))

        self.toggle_block_btn = ctk.CTkButton(
            controls, text="Block Selected", width=120, fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"], corner_radius=8,
            command=self._on_toggle_block_selected,
        )
        self.toggle_block_btn.pack(side="left")

        # ---- Table (ttk.Treeview styled dark) ----
        self._setup_treeview_style()
        columns = ("platform", "username", "followers", "following", "verdict",
                   "confidence", "risk", "status", "blocked", "why")
        self.tree = ttk.Treeview(card, columns=columns, show="headings", style="Dark.Treeview", height=14)

        headings = {
            "platform": "Platform", "username": "Username", "followers": "Followers",
            "following": "Following", "verdict": "Verdict", "confidence": "Confidence",
            "risk": "Risk", "status": "Status", "blocked": "Blocked", "why": "Reasons",
        }
        widths = {
            "platform": 85, "username": 120, "followers": 75, "following": 75,
            "verdict": 65, "confidence": 85, "risk": 65, "status": 90, "blocked": 70, "why": 230,
        }
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="w")

        scrollbar = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=(0, 20))
        scrollbar.pack(side="right", fill="y", padx=(0, 20), pady=(0, 20))

        self.tree.tag_configure("fake", foreground=COLORS["danger"])
        self.tree.tag_configure("real", foreground=COLORS["accent"])
        self.tree.tag_configure("blocked_row", foreground=COLORS["blocked"])

        # ---- Model Performance section ----
        self._build_model_performance_section(outer_scroll)

    def _build_model_performance_section(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLORS["surface"], corner_radius=14)
        card.pack(fill="both", expand=True, padx=PAD_X, pady=(0, PAD_Y))

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 10))
        ctk.CTkLabel(header, text="📐 Model Performance", font=FONTS["heading"],
                     text_color=COLORS["text"]).pack(side="left")

        self.metrics_platform_var = ctk.StringVar(value="Instagram")
        metrics_platform_menu = ctk.CTkOptionMenu(
            header, values=["Instagram", "Twitter / X"], variable=self.metrics_platform_var,
            command=lambda _v: self._load_metrics(),
            fg_color=COLORS["surface_light"], button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"], text_color=COLORS["text"],
            width=140, corner_radius=8,
        )
        metrics_platform_menu.pack(side="right")

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=20, pady=(0, 20))

        tiles_row = ctk.CTkFrame(body, fg_color="transparent")
        tiles_row.pack(fill="x", pady=(0, 16))
        for i in range(5):
            tiles_row.grid_columnconfigure(i, weight=1, uniform="metric")

        self.accuracy_tile = MetricTile(tiles_row, "Accuracy")
        self.accuracy_tile.grid(row=0, column=0, sticky="ew", padx=4)
        self.precision_tile = MetricTile(tiles_row, "Precision")
        self.precision_tile.grid(row=0, column=1, sticky="ew", padx=4)
        self.recall_tile = MetricTile(tiles_row, "Recall")
        self.recall_tile.grid(row=0, column=2, sticky="ew", padx=4)
        self.f1_tile = MetricTile(tiles_row, "F1-Score")
        self.f1_tile.grid(row=0, column=3, sticky="ew", padx=4)
        self.rocauc_tile = MetricTile(tiles_row, "ROC-AUC")
        self.rocauc_tile.grid(row=0, column=4, sticky="ew", padx=4)

        split_row = ctk.CTkFrame(body, fg_color="transparent")
        split_row.pack(fill="x")
        split_row.grid_columnconfigure(0, weight=1)
        split_row.grid_columnconfigure(1, weight=1)

        # Confusion matrix (toggle-able)
        cm_col = ctk.CTkFrame(split_row, fg_color=COLORS["surface_light"], corner_radius=10)
        cm_col.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        cm_header = ctk.CTkFrame(cm_col, fg_color="transparent")
        cm_header.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(cm_header, text="Confusion Matrix", font=FONTS["label"],
                     text_color=COLORS["text"]).pack(side="left")
        self.cm_visible = False
        self.cm_toggle_btn = ctk.CTkButton(
            cm_header, text="Show", width=70, height=26, fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"], corner_radius=6, command=self._toggle_confusion_matrix,
        )
        self.cm_toggle_btn.pack(side="right")
        self.cm_body = ctk.CTkFrame(cm_col, fg_color="transparent")
        self.cm_meta_label = ctk.CTkLabel(cm_col, text="", font=FONTS["stat_label"],
                                           text_color=COLORS["text_muted"])
        self.cm_meta_label.pack(padx=14, pady=(0, 12), anchor="w")

        # Feature importance
        fi_col = ctk.CTkFrame(split_row, fg_color=COLORS["surface_light"], corner_radius=10)
        fi_col.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(fi_col, text="Feature Importance", font=FONTS["label"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", padx=14, pady=(12, 8))
        self.fi_body = ctk.CTkFrame(fi_col, fg_color="transparent")
        self.fi_body.pack(fill="x", padx=14, pady=(0, 14))

        self.metrics_error_label = ctk.CTkLabel(body, text="", font=FONTS["subheading"],
                                                 text_color=COLORS["danger"])

    def _toggle_confusion_matrix(self):
        if self.cm_visible:
            self.cm_body.pack_forget()
            self.cm_toggle_btn.configure(text="Show")
        else:
            self.cm_body.pack(fill="x", padx=14, pady=(0, 8))
            self.cm_toggle_btn.configure(text="Hide")
        self.cm_visible = not self.cm_visible

    def _setup_treeview_style(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Dark.Treeview",
            background=COLORS["surface_light"],
            foreground=COLORS["text"],
            fieldbackground=COLORS["surface_light"],
            borderwidth=0,
            rowheight=28,
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=COLORS["surface"],
            foreground=COLORS["text_muted"],
            borderwidth=0,
            font=FONTS["label"],
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", COLORS["primary"])],
            foreground=[("selected", "#ffffff")],
        )

    def refresh(self):
        self._load_stats()
        self._load_accounts()
        self._load_metrics()

    def _load_stats(self):
        try:
            stats = fetch_dashboard_stats()
            self.total_card.set_value(stats["total_accounts"])
            self.flagged_card.set_value(stats["flagged_accounts"])
            self.blocked_card.set_value(stats.get("blocked_accounts", 0))
            self.fake_card.set_value(stats["fake_predicted"])
            self.real_card.set_value(stats["real_predicted"])
            self.distribution_pie.set_values(stats["fake_predicted"], stats["real_predicted"])
        except APIError:
            for card in (self.total_card, self.flagged_card, self.blocked_card, self.fake_card, self.real_card):
                card.set_value("!")

    def _load_accounts(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._accounts_by_id = {}

        platform_map = {"All Platforms": "", "Instagram": "instagram", "Twitter / X": "twitter"}
        platform = platform_map.get(self.platform_var.get(), "")

        try:
            accounts = fetch_accounts(flagged_only=self.flagged_only_var.get(), platform=platform)
        except APIError as e:
            self.tree.insert("", "end", values=("Error", str(e), "", "", "", "", "", "", "", ""))
            return

        if not accounts:
            self.tree.insert("", "end", values=("-", "No accounts found", "", "", "", "", "", "", "", ""))
            return

        for acc in accounts:
            report = acc.get("report") or {}
            input_data = acc.get("input_data") or {}
            platform_label = "Instagram" if acc["platform"] == "instagram" else "Twitter/X"
            verdict = "FAKE" if acc["is_fake"] else "REAL"
            confidence_pct = f"{round(acc['confidence'] * 100, 1)}%"

            risk_level = report.get("risk_level", "-")
            risk_score = report.get("risk_score")
            risk_label = f"{risk_level} ({risk_score}%)" if risk_score is not None else risk_level

            status = report.get("status") or ("FLAGGED" if acc["flagged"] else "Not Flagged")
            is_blocked = bool(acc.get("blocked"))

            top_reasons = report.get("top_reasons")
            if top_reasons:
                why = ", ".join(top_reasons[:2])
            else:
                suspicious = report.get("suspicious_signals", "-")
                total = report.get("total_signals_checked", "-")
                why = f"{suspicious}/{total} signals" if report else "-"

            tag = "blocked_row" if is_blocked else ("fake" if acc["is_fake"] else "real")
            self._accounts_by_id[str(acc["id"])] = acc

            self.tree.insert("", "end", iid=str(acc["id"]), values=(
                platform_label,
                acc["username"],
                input_data.get("follower_count", "-"),
                input_data.get("following_count", "-"),
                verdict,
                confidence_pct,
                risk_label,
                status,
                "🚫 Yes" if is_blocked else "No",
                why,
            ), tags=(tag,))

    def _on_toggle_block_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select an account row in the table first.")
            return
        account_id = selection[0]
        acc = getattr(self, "_accounts_by_id", {}).get(account_id)
        if not acc:
            return
        try:
            if acc.get("blocked"):
                unblock_account(int(account_id))
            else:
                block_account(int(account_id))
        except APIError as e:
            messagebox.showerror("Error", str(e))
        finally:
            self.refresh()

    def _load_metrics(self):
        platform = "instagram" if self.metrics_platform_var.get() == "Instagram" else "twitter"

        for widget in self.cm_body.winfo_children():
            widget.destroy()
        for widget in self.fi_body.winfo_children():
            widget.destroy()
        self.metrics_error_label.pack_forget()

        try:
            metrics = fetch_model_metrics(platform)
        except APIError as e:
            self.accuracy_tile.set_value("!")
            self.precision_tile.set_value("!")
            self.recall_tile.set_value("!")
            self.f1_tile.set_value("!")
            self.rocauc_tile.set_value("!")
            self.metrics_error_label.configure(text=str(e))
            self.metrics_error_label.pack(pady=(4, 0))
            self.cm_meta_label.configure(text="")
            return

        self.accuracy_tile.set_value(f"{round(metrics['accuracy'] * 100, 1)}%")
        self.precision_tile.set_value(f"{round(metrics['precision'] * 100, 1)}%")
        self.recall_tile.set_value(f"{round(metrics['recall'] * 100, 1)}%")
        self.f1_tile.set_value(f"{round(metrics['f1_score'] * 100, 1)}%")
        self.rocauc_tile.set_value(round(metrics["roc_auc"], 3))

        cm = metrics.get("confusion_matrix") or {}
        matrix = cm.get("matrix")
        labels = cm.get("labels", ["Real (0)", "Fake (1)"])
        if matrix:
            ConfusionMatrixHeatmap(self.cm_body, matrix, labels, fg_color="transparent").pack(pady=(4, 8))
            ConfusionMatrixTable(self.cm_body, matrix, labels).pack(pady=(4, 4))
        self.cm_meta_label.configure(
            text=f"Evaluated on {metrics.get('test_set_size', '-')} held-out accounts "
                 f"(trained on {metrics.get('train_set_size', '-')})"
        )
        if self.cm_visible:
            self.cm_body.pack(fill="x", padx=14, pady=(0, 8))

        importances = metrics.get("feature_importances") or {}
        max_importance = max(importances.values()) if importances else 1
        for name, importance in importances.items():
            FeatureImportanceBar(self.fi_body, name, importance, max_importance).pack(fill="x", pady=3)
