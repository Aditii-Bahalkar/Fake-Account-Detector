"""
Analyze Account page - mirrors frontend/index.html + js/form.js

This page now works like an AI investigator: profile + behavior + optional
spam/fake-news signals go in, and a full Investigation Report comes out
(profile analysis, behavior analysis, spam analysis, fake news indicators,
top reasons, risk meter, and auto-flag status).
"""

import os
import customtkinter as ctk
from tkinter import filedialog, messagebox
from theme import COLORS, FONTS
from api_client import predict_account, block_account, unblock_account, APIError
from widgets.charts import VerdictDonut, RiskGauge
from pdf_report import generate_account_pdf

PAD_X = 20
PAD_Y = 10


class LabeledEntry(ctk.CTkFrame):
    """A label + entry field pair, styled like the web form-group."""

    def __init__(self, master, label_text, default_value="0", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.label = ctk.CTkLabel(self, text=label_text, font=FONTS["label"],
                                   text_color=COLORS["text_muted"], anchor="w")
        self.label.pack(fill="x", pady=(0, 4))
        self.entry = ctk.CTkEntry(self, fg_color=COLORS["surface_light"],
                                   border_color=COLORS["border"], text_color=COLORS["text"],
                                   corner_radius=8)
        self.entry.insert(0, default_value)
        self.entry.pack(fill="x")

    def get_int(self, default=0):
        try:
            return int(float(self.entry.get()))
        except ValueError:
            return default

    def get_float(self, default=0.0):
        try:
            return float(self.entry.get())
        except ValueError:
            return default


class LabeledDropdown(ctk.CTkFrame):
    """A label + Yes/No (or custom options) dropdown pair."""

    def __init__(self, master, label_text, options=("Yes", "No"), **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.label = ctk.CTkLabel(self, text=label_text, font=FONTS["label"],
                                   text_color=COLORS["text_muted"], anchor="w")
        self.label.pack(fill="x", pady=(0, 4))
        self.var = ctk.StringVar(value=options[0])
        self.dropdown = ctk.CTkOptionMenu(self, values=list(options), variable=self.var,
                                           fg_color=COLORS["surface_light"],
                                           button_color=COLORS["primary"],
                                           button_hover_color=COLORS["primary_hover"],
                                           text_color=COLORS["text"], corner_radius=8)
        self.dropdown.pack(fill="x")

    def get_bool(self):
        return self.var.get() == "Yes"


class SignalRow(ctk.CTkFrame):
    """A single ✅/⚠️ finding row inside the report."""

    def __init__(self, master, message, suspicious, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        icon = "⚠️" if suspicious else "✅"
        color = COLORS["warning"] if suspicious else COLORS["text_muted"]
        ctk.CTkLabel(self, text=icon, font=FONTS["body"], width=24).pack(side="left")
        ctk.CTkLabel(self, text=message, font=FONTS["body"], text_color=color,
                     anchor="w", justify="left", wraplength=380).pack(side="left", fill="x", expand=True)


class KeyValueRow(ctk.CTkFrame):
    """A 'Label ......... Value' row, used in the Spam Analysis section."""

    def __init__(self, master, label, value, value_color=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        ctk.CTkLabel(self, text=label, font=FONTS["body"], text_color=COLORS["text_muted"],
                     anchor="w").pack(side="left")
        ctk.CTkLabel(self, text=value, font=FONTS["button"],
                     text_color=value_color or COLORS["text"], anchor="e").pack(side="right")


class RiskMeter(ctk.CTkFrame):
    """Visual risk bar: Low = green, Medium = yellow, High = red."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.bar = ctk.CTkProgressBar(self, height=16, corner_radius=8,
                                       fg_color=COLORS["surface"], progress_color=COLORS["success"])
        self.bar.set(0)
        self.bar.pack(fill="x", pady=(0, 6))
        self.label = ctk.CTkLabel(self, text="", font=FONTS["button"], text_color=COLORS["text"])
        self.label.pack()

    def set_risk(self, score, level):
        colors = {"Low": COLORS["success"], "Medium": COLORS["warning"], "High": COLORS["danger"]}
        self.bar.configure(progress_color=colors.get(level, COLORS["primary"]))
        self.bar.set(max(0.0, min(1.0, score / 100)))
        self.label.configure(text=f"{score}%  •  {level} Risk", text_color=colors.get(level, COLORS["text"]))


class AnalyzePage(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build_ui()

    def _build_ui(self):
        # ---- Card container ----
        card = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=14)
        card.pack(fill="both", expand=True, padx=PAD_X, pady=PAD_Y)

        ctk.CTkLabel(card, text="🕵️ Investigate an Account", font=FONTS["heading"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", padx=24, pady=(20, 2))
        ctk.CTkLabel(card, text="Choose a platform, enter profile/behavior details, then optionally add "
                                 "spam and fake-news signals for a deeper investigation.",
                     font=FONTS["subheading"], text_color=COLORS["text_muted"], anchor="w",
                     wraplength=560, justify="left"
                     ).pack(fill="x", padx=24, pady=(0, 16))

        scroll = ctk.CTkScrollableFrame(card, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        # ---- Platform selector ----
        ctk.CTkLabel(scroll, text="Platform", font=FONTS["label"],
                     text_color=COLORS["text_muted"], anchor="w").pack(fill="x", pady=(0, 4))
        self.platform_var = ctk.StringVar(value="Instagram")
        platform_menu = ctk.CTkOptionMenu(
            scroll, values=["Instagram", "Twitter / X"], variable=self.platform_var,
            command=self._on_platform_change, fg_color=COLORS["surface_light"],
            button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"],
            text_color=COLORS["text"], corner_radius=8,
        )
        platform_menu.pack(fill="x", pady=(0, 16))

        # ---- Username ----
        self.username_field = LabeledEntry(scroll, "Username", default_value="")
        self.username_field.entry.configure(placeholder_text="e.g. john_doe123")
        self.username_field.pack(fill="x", pady=(0, 14))

        # ---- Instagram fields ----
        self.instagram_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        self._build_instagram_fields(self.instagram_frame)

        # ---- Twitter fields ----
        self.twitter_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        self._build_twitter_fields(self.twitter_frame)

        self.instagram_frame.pack(fill="x")
        # twitter_frame starts hidden

        # ---- Advanced investigation fields (shared, optional) ----
        self._build_advanced_fields(scroll)

        # ---- Submit button ----
        self.submit_btn = ctk.CTkButton(
            scroll, text="Investigate Account", font=FONTS["button"],
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            corner_radius=8, height=42, command=self._on_submit,
        )
        self.submit_btn.pack(fill="x", pady=(16, 0))

        # ---- Result box ----
        self.result_label = ctk.CTkLabel(
            scroll, text="", font=FONTS["button"], corner_radius=10,
            height=48, fg_color=COLORS["surface_light"],
        )
        # packed dynamically when there's a result

        # ---- Report section ----
        self.report_frame = ctk.CTkFrame(scroll, fg_color="transparent")

        self.status_label = ctk.CTkLabel(
            self.report_frame, text="", font=FONTS["heading"], corner_radius=10, height=40,
        )

        # ---- Action row: block/unblock + download PDF ----
        self.action_row = ctk.CTkFrame(self.report_frame, fg_color="transparent")
        self.block_btn = ctk.CTkButton(
            self.action_row, text="🚫 Block Account", font=FONTS["button"], height=36,
            fg_color=COLORS["danger"], hover_color=COLORS["danger_hover"],
            corner_radius=8, command=self._on_toggle_block,
        )
        self.block_btn.pack(side="left", padx=(0, 10))
        self.pdf_btn = ctk.CTkButton(
            self.action_row, text="🧾 Download PDF Report", font=FONTS["button"], height=36,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            corner_radius=8, command=self._on_download_pdf,
        )
        self.pdf_btn.pack(side="left")

        # ---- Visual charts: verdict donut + risk gauge ----
        self.charts_row = ctk.CTkFrame(self.report_frame, fg_color="transparent")
        self.verdict_donut = VerdictDonut(self.charts_row, real_pct=50, fake_pct=50)
        self.verdict_donut.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.risk_gauge_frame = ctk.CTkFrame(self.charts_row, fg_color=COLORS["surface_light"], corner_radius=10)
        self.risk_gauge_frame.pack(side="left", fill="both", expand=True, padx=(8, 0))
        ctk.CTkLabel(self.risk_gauge_frame, text="📈 Risk Meter", font=FONTS["label"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", padx=16, pady=(12, 0), anchor="w")
        self.risk_gauge = RiskGauge(self.risk_gauge_frame, fg_color="transparent")
        self.risk_gauge.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.risk_meter = RiskMeter(self.risk_gauge_frame)
        self.risk_meter.pack(fill="x", padx=16, pady=(0, 12))

        self.reasons_section = self._make_report_section(self.report_frame, "🔎 Top Reasons Behind Prediction")
        self.profile_section = self._make_report_section(self.report_frame, "🪪 Profile Analysis")
        self.behavior_section = self._make_report_section(self.report_frame, "📊 Behavior Analysis")

        self.spam_section = self._make_report_section(self.report_frame, "🚫 Spam Analysis")
        self.fake_news_section = self._make_report_section(self.report_frame, "📰 Fake News Indicators")

        self.summary_label = ctk.CTkLabel(
            self.report_frame, text="", font=FONTS["subheading"],
            text_color=COLORS["text_muted"], wraplength=500, justify="center",
        )

    def _make_report_section(self, parent, title):
        section = ctk.CTkFrame(parent, fg_color=COLORS["surface_light"], corner_radius=10)
        ctk.CTkLabel(section, text=title, font=FONTS["label"], text_color=COLORS["text"],
                     anchor="w").pack(fill="x", padx=16, pady=(12, 8), anchor="w")
        body = ctk.CTkFrame(section, fg_color="transparent")
        body.pack(fill="x", padx=16, pady=(0, 12))
        section.body = body
        return section

    def _build_instagram_fields(self, parent):
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))
        self.ig_has_pic = LabeledDropdown(row1, "Has Profile Picture?")
        self.ig_has_pic.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.ig_private = LabeledDropdown(row1, "Private Account?", options=("No", "Yes"))
        self.ig_private.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 12))
        self.ig_username_length = LabeledEntry(row2, "Username Length", "11")
        self.ig_username_length.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.ig_username_digits = LabeledEntry(row2, "Digits in Username", "0")
        self.ig_username_digits.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row3 = ctk.CTkFrame(parent, fg_color="transparent")
        row3.pack(fill="x", pady=(0, 12))
        self.ig_bio_length = LabeledEntry(row3, "Bio Length (characters)", "40")
        self.ig_bio_length.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.ig_media_count = LabeledEntry(row3, "Number of Posts", "20")
        self.ig_media_count.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row4 = ctk.CTkFrame(parent, fg_color="transparent")
        row4.pack(fill="x", pady=(0, 12))
        self.ig_followers = LabeledEntry(row4, "Follower Count", "300")
        self.ig_followers.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.ig_following = LabeledEntry(row4, "Following Count", "250")
        self.ig_following.pack(side="left", fill="x", expand=True, padx=(8, 0))

        self.ig_account_age = LabeledEntry(parent, "Account Age (days)", "365")
        self.ig_account_age.pack(fill="x", pady=(0, 4))

    def _build_twitter_fields(self, parent):
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))
        self.tw_has_pic = LabeledDropdown(row1, "Has Profile Picture?")
        self.tw_has_pic.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.tw_bio_length = LabeledEntry(row1, "Bio Length (characters)", "80")
        self.tw_bio_length.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 12))
        self.tw_account_age = LabeledEntry(row2, "Account Age (days)", "900")
        self.tw_account_age.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.tw_statuses = LabeledEntry(row2, "Total Tweets Posted", "1200")
        self.tw_statuses.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row3 = ctk.CTkFrame(parent, fg_color="transparent")
        row3.pack(fill="x", pady=(0, 12))
        self.tw_followers = LabeledEntry(row3, "Follower Count", "500")
        self.tw_followers.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.tw_following = LabeledEntry(row3, "Following Count", "300")
        self.tw_following.pack(side="left", fill="x", expand=True, padx=(8, 0))

        self.tw_listed = LabeledEntry(parent, "Public List Count", "2")
        self.tw_listed.pack(fill="x", pady=(0, 4))

    def _build_advanced_fields(self, parent):
        """Optional Behavior / Spam / Fake-News investigation fields, shared by
        both platforms. All default to 0 / No, so leaving them alone doesn't
        change the prediction - they only feed the rule-based investigation
        (Spam Analysis, Fake News Indicators, Risk Meter, Top Reasons)."""
        toggle_row = ctk.CTkFrame(parent, fg_color="transparent")
        toggle_row.pack(fill="x", pady=(6, 8))
        self.advanced_visible = ctk.BooleanVar(value=False)
        self.advanced_toggle_btn = ctk.CTkButton(
            toggle_row, text="▸ Advanced Investigation (optional: behavior, spam, fake news)",
            font=FONTS["subheading"], fg_color="transparent", hover_color=COLORS["surface_light"],
            text_color=COLORS["primary"], anchor="w", command=self._toggle_advanced,
        )
        self.advanced_toggle_btn.pack(fill="x")

        self.advanced_frame = ctk.CTkFrame(parent, fg_color=COLORS["surface_light"], corner_radius=10)

        inner = ctk.CTkFrame(self.advanced_frame, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)

        ctk.CTkLabel(inner, text="Behavior Analysis", font=FONTS["label"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", pady=(0, 8))
        row1 = ctk.CTkFrame(inner, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 10))
        self.posts_per_day = LabeledEntry(row1, "Posts Per Day", "0")
        self.posts_per_day.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.avg_gap_minutes = LabeledEntry(row1, "Avg. Time Between Posts (min)", "0")
        self.avg_gap_minutes.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row2 = ctk.CTkFrame(inner, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 10))
        self.external_link_pct = LabeledEntry(row2, "External Links Shared (%)", "0")
        self.external_link_pct.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.duplicate_post_pct = LabeledEntry(row2, "Duplicate Posts (%)", "0")
        self.duplicate_post_pct.pack(side="left", fill="x", expand=True, padx=(8, 0))

        self.spam_keyword_count = LabeledEntry(inner, "Spam Keyword Count", "0")
        self.spam_keyword_count.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(inner, text="Spam Analysis", font=FONTS["label"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", pady=(0, 8))
        row3 = ctk.CTkFrame(inner, fg_color="transparent")
        row3.pack(fill="x", pady=(0, 10))
        self.spam_links_count = LabeledEntry(row3, "Spam Links Count", "0")
        self.spam_links_count.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.repeated_hashtags = LabeledDropdown(row3, "Repeated Hashtags?", options=("No", "Yes"))
        self.repeated_hashtags.pack(side="left", fill="x", expand=True, padx=(8, 0))

        ctk.CTkLabel(inner, text="Fake News Indicators", font=FONTS["label"],
                     text_color=COLORS["text"], anchor="w").pack(fill="x", pady=(14, 8))
        row4 = ctk.CTkFrame(inner, fg_color="transparent")
        row4.pack(fill="x", pady=(0, 10))
        self.suspicious_urls = LabeledDropdown(row4, "Suspicious URLs?", options=("No", "Yes"))
        self.suspicious_urls.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.sensational_keywords = LabeledDropdown(row4, "Sensational Keywords?", options=("No", "Yes"))
        self.sensational_keywords.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row5 = ctk.CTkFrame(inner, fg_color="transparent")
        row5.pack(fill="x")
        self.mass_reposting = LabeledDropdown(row5, "Mass Reposting?", options=("No", "Yes"))
        self.mass_reposting.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.copy_pasted_content = LabeledDropdown(row5, "Copy-Pasted Content?", options=("No", "Yes"))
        self.copy_pasted_content.pack(side="left", fill="x", expand=True, padx=(8, 0))

    def _toggle_advanced(self):
        if self.advanced_visible.get():
            self.advanced_frame.pack_forget()
            self.advanced_toggle_btn.configure(text="▸ Advanced Investigation (optional: behavior, spam, fake news)")
        else:
            self.advanced_frame.pack(fill="x", pady=(0, 14))
            self.advanced_toggle_btn.configure(text="▾ Advanced Investigation (optional: behavior, spam, fake news)")
        self.advanced_visible.set(not self.advanced_visible.get())

    def _on_platform_change(self, _value=None):
        if self.platform_var.get() == "Instagram":
            self.twitter_frame.pack_forget()
            self.instagram_frame.pack(fill="x")
        else:
            self.instagram_frame.pack_forget()
            self.twitter_frame.pack(fill="x")
        self._clear_result()

    def _clear_result(self):
        self.result_label.pack_forget()
        self.report_frame.pack_forget()

    def _advanced_payload(self):
        """Optional fields shared by both platforms - only included if the
        Advanced Investigation section has been touched (still safe to always
        send since 0/No are the neutral defaults)."""
        return {
            "posts_per_day": self.posts_per_day.get_float(),
            "avg_time_between_posts_minutes": self.avg_gap_minutes.get_float(),
            "external_link_pct": self.external_link_pct.get_float(),
            "duplicate_post_pct": self.duplicate_post_pct.get_float(),
            "spam_keyword_count": self.spam_keyword_count.get_float(),
            "spam_links_count": self.spam_links_count.get_float(),
            "repeated_hashtags": self.repeated_hashtags.get_bool(),
            "suspicious_urls": self.suspicious_urls.get_bool(),
            "sensational_keywords": self.sensational_keywords.get_bool(),
            "mass_reposting": self.mass_reposting.get_bool(),
            "copy_pasted_content": self.copy_pasted_content.get_bool(),
        }

    def _build_payload(self):
        username = self.username_field.entry.get().strip() or "unknown"
        if self.platform_var.get() == "Instagram":
            payload = {
                "platform": "instagram",
                "username": username,
                "has_profile_picture": self.ig_has_pic.get_bool(),
                "is_private": self.ig_private.get_bool(),
                "username_length": self.ig_username_length.get_int(),
                "username_digit_count": self.ig_username_digits.get_int(),
                "bio_length": self.ig_bio_length.get_int(),
                "media_count": self.ig_media_count.get_int(),
                "follower_count": self.ig_followers.get_int(),
                "following_count": self.ig_following.get_int(),
                "account_age_days": self.ig_account_age.get_int(default=1),
            }
        else:
            payload = {
                "platform": "twitter",
                "username": username,
                "has_profile_picture": self.tw_has_pic.get_bool(),
                "bio_length": self.tw_bio_length.get_int(),
                "account_age_days": self.tw_account_age.get_int(default=1),
                "statuses_count": self.tw_statuses.get_int(),
                "follower_count": self.tw_followers.get_int(),
                "following_count": self.tw_following.get_int(),
                "listed_count": self.tw_listed.get_int(),
            }
        payload.update(self._advanced_payload())
        return payload

    def _on_submit(self):
        payload = self._build_payload()
        self.submit_btn.configure(state="disabled", text="Investigating...")
        self.update_idletasks()

        try:
            data = predict_account(payload)
            self._render_result(data)
        except APIError as e:
            self._render_error(str(e))
        finally:
            self.submit_btn.configure(state="normal", text="Investigate Account")

    def _render_error(self, message):
        self._clear_result()
        self.result_label.configure(
            text=f"Error: {message}",
            fg_color=COLORS["danger_bg"], text_color=COLORS["danger"],
        )
        self.result_label.pack(fill="x", pady=(16, 0))

    def _render_result(self, data):
        self._clear_result()

        is_fake = data["is_fake"]
        confidence_pct = round(data["confidence"] * 100, 1)
        platform_label = "Instagram" if self.platform_var.get() == "Instagram" else "Twitter/X"
        flag_text = " — Auto-flagged 🚩" if data.get("flagged") else ""
        verdict = "FAKE" if is_fake else "REAL"

        bg = COLORS["danger_bg"] if is_fake else COLORS["success_bg"]
        fg = COLORS["danger"] if is_fake else COLORS["success"]

        self.result_label.configure(
            text=f"[{platform_label}] Verdict: {verdict} ({confidence_pct}% confidence){flag_text}",
            fg_color=bg, text_color=fg,
        )
        self.result_label.pack(fill="x", pady=(16, 0))

        report = data.get("report")
        if not report:
            return

        # ---- Status banner ----
        status = report.get("status", "Not Flagged")
        status_bg = COLORS["danger_bg"] if status == "FLAGGED" else COLORS["success_bg"]
        status_fg = COLORS["danger"] if status == "FLAGGED" else COLORS["success"]
        self.status_label.configure(
            text=f"Status: {status}", fg_color=status_bg, text_color=status_fg,
        )
        self.status_label.pack(fill="x", pady=(16, 12))

        # ---- Store state for PDF download / block actions ----
        self._last_platform = self.platform_var.get()
        self._last_username = self.username_field.entry.get().strip() or "unknown"
        self._last_is_fake = is_fake
        self._last_confidence = data["confidence"]
        self._last_report = report
        account = data.get("account") or {}
        self._last_account_id = account.get("id")
        self._last_blocked = bool(account.get("blocked"))

        # ---- Charts: verdict donut + risk gauge ----
        fake_pct = confidence_pct if is_fake else round(100 - confidence_pct, 1)
        real_pct = round(100 - fake_pct, 1)
        self.verdict_donut.set_values(real_pct, fake_pct)
        self.risk_gauge.set_value(report.get("risk_score", 0), report.get("risk_level", "Low"))
        self.risk_meter.set_risk(report.get("risk_score", 0), report.get("risk_level", "Low"))
        self.charts_row.pack(fill="x", pady=(0, 12))

        # ---- Action row ----
        self._update_block_button()
        self.action_row.pack(fill="x", pady=(0, 12))

        # ---- Top reasons ----
        for widget in self.reasons_section.body.winfo_children():
            widget.destroy()
        top_reasons = report.get("top_reasons") or []
        if top_reasons:
            for i, reason in enumerate(top_reasons, start=1):
                ctk.CTkLabel(
                    self.reasons_section.body, text=f"{i}. {reason}", font=FONTS["body"],
                    text_color=COLORS["text"], anchor="w", justify="left", wraplength=440,
                ).pack(fill="x", pady=3)
        else:
            ctk.CTkLabel(
                self.reasons_section.body, text="No suspicious signals found.",
                font=FONTS["body"], text_color=COLORS["text_muted"], anchor="w",
            ).pack(fill="x", pady=3)
        self.reasons_section.pack(fill="x", pady=(0, 12))

        # ---- Profile / Behavior ----
        for widget in self.profile_section.body.winfo_children():
            widget.destroy()
        for widget in self.behavior_section.body.winfo_children():
            widget.destroy()

        for finding in report["profile_analysis"]:
            SignalRow(self.profile_section.body, finding["message"], finding["suspicious"]).pack(fill="x", pady=3)
        for finding in report["behavior_tracking"]:
            SignalRow(self.behavior_section.body, finding["message"], finding["suspicious"]).pack(fill="x", pady=3)

        self.profile_section.pack(fill="x", pady=(0, 12))
        self.behavior_section.pack(fill="x", pady=(0, 12))

        # ---- Spam analysis ----
        for widget in self.spam_section.body.winfo_children():
            widget.destroy()
        spam = report.get("spam_analysis") or {}
        if spam:
            KeyValueRow(self.spam_section.body, "Spam Links", spam.get("spam_links", "-")).pack(fill="x", pady=2)
            KeyValueRow(self.spam_section.body, "Spam Keywords", spam.get("spam_keywords", "-")).pack(fill="x", pady=2)
            KeyValueRow(self.spam_section.body, "Repeated Messages", spam.get("repeated_messages", "-")).pack(fill="x", pady=2)
            KeyValueRow(self.spam_section.body, "Repeated Hashtags", spam.get("repeated_hashtags", "-")).pack(fill="x", pady=2)
            score_color = COLORS["danger"] if spam.get("score", 0) >= 3 else (
                COLORS["warning"] if spam.get("score", 0) >= 1 else COLORS["success"])
            KeyValueRow(self.spam_section.body, "Overall Spam Score",
                        f"{spam.get('score', 0)} / {spam.get('max_score', 4)}",
                        value_color=score_color).pack(fill="x", pady=(8, 2))
        self.spam_section.pack(fill="x", pady=(0, 12))

        # ---- Fake news indicators ----
        for widget in self.fake_news_section.body.winfo_children():
            widget.destroy()
        fake_news = report.get("fake_news_analysis") or {}
        if fake_news:
            SignalRow(self.fake_news_section.body, "Suspicious URLs", fake_news.get("suspicious_urls", False)).pack(fill="x", pady=3)
            SignalRow(self.fake_news_section.body, "Repeated Sensational Keywords", fake_news.get("repeated_sensational_keywords", False)).pack(fill="x", pady=3)
            SignalRow(self.fake_news_section.body, "Mass Reposting", fake_news.get("mass_reposting", False)).pack(fill="x", pady=3)
            SignalRow(self.fake_news_section.body, "Copy-Pasted Content", fake_news.get("copy_pasted_content", False)).pack(fill="x", pady=3)
            risk = fake_news.get("risk", "Low")
            risk_color = {"Low": COLORS["success"], "Medium": COLORS["warning"], "High": COLORS["danger"]}.get(risk, COLORS["text"])
            KeyValueRow(self.fake_news_section.body, "Fake News Risk", risk, value_color=risk_color).pack(fill="x", pady=(8, 2))
        self.fake_news_section.pack(fill="x", pady=(0, 12))

        self.summary_label.configure(text=report["verdict_summary"])
        self.summary_label.pack(fill="x", pady=(4, 0))

        self.report_frame.pack(fill="x", pady=(16, 0))

    def _update_block_button(self):
        if self._last_blocked:
            self.block_btn.configure(text="✅ Unblock Account", fg_color=COLORS["success"],
                                      hover_color=COLORS["success"])
        else:
            self.block_btn.configure(text="🚫 Block Account", fg_color=COLORS["danger"],
                                      hover_color=COLORS["danger_hover"])
        self.block_btn.configure(state="normal" if self._last_account_id else "disabled")

    def _on_toggle_block(self):
        if not self._last_account_id:
            return
        self.block_btn.configure(state="disabled")
        try:
            if self._last_blocked:
                result = unblock_account(self._last_account_id)
            else:
                result = block_account(self._last_account_id)
            self._last_blocked = bool(result.get("blocked"))
        except APIError as e:
            messagebox.showerror("Error", str(e))
        finally:
            self._update_block_button()

    def _on_download_pdf(self):
        default_name = f"{self._last_platform}_{self._last_username}_report.pdf".replace(" ", "_")
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF files", "*.pdf")],
            title="Save Account Investigation Report",
        )
        if not path:
            return
        try:
            generate_account_pdf(
                path,
                platform="Instagram" if self._last_platform == "Instagram" else "Twitter/X",
                username=self._last_username,
                is_fake=self._last_is_fake,
                confidence=self._last_confidence,
                report=self._last_report,
            )
            messagebox.showinfo("Report Saved", f"Report saved to:\n{os.path.abspath(path)}")
        except Exception as e:
            messagebox.showerror("Error", f"Could not generate PDF: {e}")
