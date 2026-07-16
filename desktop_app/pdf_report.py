"""
Generates a downloadable PDF "Account Investigation Report" from a
prediction result (verdict + report dict), including a verdict donut
chart rendered via matplotlib and embedded as an image.
"""

import io
import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors as rl_colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER

INK = rl_colors.HexColor("#14120f")
AMBER = rl_colors.HexColor("#c78d2b")
TEAL = rl_colors.HexColor("#2ea3a3")
RED = rl_colors.HexColor("#e0503f")
GREEN = rl_colors.HexColor("#4fa571")
MUTED = rl_colors.HexColor("#6b6558")
LIGHT_BG = rl_colors.HexColor("#f4f1ea")


def _donut_image_bytes(real_pct, fake_pct, is_fake):
    """Renders a small matplotlib donut chart to PNG bytes for embedding."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(2.6, 2.6), dpi=160)
    values = [max(fake_pct, 0.001), max(real_pct, 0.001)]
    colors = ["#e0503f", "#2ea3a3"]
    ax.pie(values, colors=colors, startangle=90, counterclock=False,
           wedgeprops=dict(width=0.38, edgecolor="white", linewidth=2))
    dominant_pct = max(fake_pct, real_pct)
    dominant_color = "#e0503f" if is_fake else "#2ea3a3"
    ax.text(0, 0.1, f"{dominant_pct:.0f}%", ha="center", va="center",
             fontsize=22, fontweight="bold", color=dominant_color)
    ax.text(0, -0.22, "FAKE" if is_fake else "REAL", ha="center", va="center",
             fontsize=11, color="#555", fontweight="bold")
    ax.set_aspect("equal")
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_account_pdf(output_path: str, platform: str, username: str,
                          is_fake: bool, confidence: float, report: dict):
    """Builds the PDF and writes it to output_path."""
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleX", parent=styles["Title"], textColor=INK, fontSize=20, spaceAfter=2)
    sub_style = ParagraphStyle("SubX", parent=styles["Normal"], textColor=MUTED, fontSize=10)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=INK, fontSize=13, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("BodyX", parent=styles["Normal"], textColor=INK, fontSize=10, leading=14)
    muted = ParagraphStyle("MutedX", parent=styles["Normal"], textColor=MUTED, fontSize=9)
    center = ParagraphStyle("CenterX", parent=body, alignment=TA_CENTER)

    doc = SimpleDocTemplate(output_path, pagesize=A4,
                             topMargin=18 * mm, bottomMargin=16 * mm,
                             leftMargin=16 * mm, rightMargin=16 * mm)
    story = []

    verdict = "FAKE" if is_fake else "REAL"
    confidence_pct = round(confidence * 100, 1)
    fake_pct = confidence_pct if is_fake else round(100 - confidence_pct, 1)
    real_pct = round(100 - fake_pct, 1)
    status = report.get("status", "Not Flagged") if report else ("FLAGGED" if is_fake else "Not Flagged")
    risk_score = report.get("risk_score", "-") if report else "-"
    risk_level = report.get("risk_level", "-") if report else "-"

    story.append(Paragraph("Account Investigation Report", title_style))
    story.append(Paragraph(
        f"Generated {datetime.datetime.now().strftime('%B %d, %Y at %H:%M')} "
        f"&bull; Fake Account Detector", sub_style))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_BG))
    story.append(Spacer(1, 12))

    # ---- Summary table ----
    verdict_color = RED if is_fake else GREEN
    summary_data = [
        ["Platform", platform.title()],
        ["Username", f"@{username}"],
        ["Verdict", verdict],
        ["Confidence", f"{confidence_pct}%"],
        ["Status", status],
        ["Risk Score", f"{risk_score} ({risk_level})" if risk_score != "-" else "-"],
    ]
    summary_table = Table(summary_data, colWidths=[85 * mm, 85 * mm])
    summary_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (0, -1), MUTED),
        ("TEXTCOLOR", (1, 0), (1, -1), INK),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (1, 2), (1, 2), verdict_color),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, LIGHT_BG),
    ]))

    # donut chart image
    try:
        img_buf = _donut_image_bytes(real_pct, fake_pct, is_fake)
        chart_img = Image(img_buf, width=55 * mm, height=55 * mm)
    except Exception:
        chart_img = Paragraph("", body)

    top_row = Table([[summary_table, chart_img]], colWidths=[100 * mm, 60 * mm])
    top_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story.append(top_row)

    if not report:
        story.append(Spacer(1, 16))
        story.append(Paragraph("No detailed investigation report was available for this prediction.", body))
        doc.build(story)
        return

    # ---- Top reasons ----
    story.append(Paragraph("Top Reasons Behind Prediction", h2))
    reasons = report.get("top_reasons") or []
    if reasons:
        for i, r in enumerate(reasons, 1):
            story.append(Paragraph(f"{i}. {r}", body))
    else:
        story.append(Paragraph("No suspicious signals found.", muted))

    def _findings_section(title, findings):
        story.append(Paragraph(title, h2))
        if not findings:
            story.append(Paragraph("No data.", muted))
            return
        rows = []
        for f in findings:
            mark = "⚠ Suspicious" if f.get("suspicious") else "✓ OK"
            mark_hex = "#e0503f" if f.get("suspicious") else "#4fa571"
            rows.append([Paragraph(f.get("message", ""), body),
                         Paragraph(f'<font color="{mark_hex}">{mark}</font>', body)])
        t = Table(rows, colWidths=[130 * mm, 30 * mm])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, LIGHT_BG),
        ]))
        story.append(t)

    _findings_section("Profile Analysis", report.get("profile_analysis"))
    _findings_section("Behavior Tracking", report.get("behavior_tracking"))

    # ---- Spam analysis ----
    spam = report.get("spam_analysis") or {}
    if spam:
        story.append(Paragraph("Spam Analysis", h2))
        spam_rows = [
            ["Spam Links", str(spam.get("spam_links", "-"))],
            ["Spam Keywords", str(spam.get("spam_keywords", "-"))],
            ["Repeated Messages", str(spam.get("repeated_messages", "-"))],
            ["Repeated Hashtags", str(spam.get("repeated_hashtags", "-"))],
            ["Overall Spam Score", f"{spam.get('score', 0)} / {spam.get('max_score', 4)}"],
        ]
        t = Table(spam_rows, colWidths=[85 * mm, 85 * mm])
        t.setStyle(TableStyle([
            ("TEXTCOLOR", (0, 0), (0, -1), MUTED), ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(t)

    # ---- Fake news indicators ----
    fake_news = report.get("fake_news_analysis") or {}
    if fake_news:
        story.append(Paragraph("Fake News Indicators", h2))
        fn_rows = [
            ["Suspicious URLs", "Yes" if fake_news.get("suspicious_urls") else "No"],
            ["Sensational Keywords", "Yes" if fake_news.get("repeated_sensational_keywords") else "No"],
            ["Mass Reposting", "Yes" if fake_news.get("mass_reposting") else "No"],
            ["Copy-Pasted Content", "Yes" if fake_news.get("copy_pasted_content") else "No"],
            ["Fake News Risk", str(fake_news.get("risk", "Low"))],
        ]
        t = Table(fn_rows, colWidths=[85 * mm, 85 * mm])
        t.setStyle(TableStyle([
            ("TEXTCOLOR", (0, 0), (0, -1), MUTED), ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(t)

    # ---- Summary ----
    summary_text = report.get("verdict_summary")
    if summary_text:
        story.append(Paragraph("Summary", h2))
        story.append(Paragraph(summary_text, body))

    story.append(Spacer(1, 18))
    story.append(HRFlowable(width="100%", thickness=0.5, color=LIGHT_BG))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "This report was generated automatically by the Fake Account Detector ML tool. "
        "It should be used as an investigative aid, not as sole grounds for action.",
        muted))

    doc.build(story)
