"""
PDF report generation using ReportLab.
"""
import os
from datetime import datetime
from pathlib import Path
from typing import Optional
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

from app.core.config import REPORTS_DIR

# Brand colours
NAVY = colors.HexColor("#0F172A")
CHARCOAL = colors.HexColor("#1E293B")
ACCENT = colors.HexColor("#3B82F6")
LIGHT_GREY = colors.HexColor("#F1F5F9")
MID_GREY = colors.HexColor("#94A3B8")
TEXT = colors.HexColor("#334155")
FAKE_RED = colors.HexColor("#EF4444")
REAL_GREEN = colors.HexColor("#22C55E")
WARN_AMBER = colors.HexColor("#F59E0B")


def _result_color(result: Optional[str]) -> colors.Color:
    if result in ("FAKE", "AI_GENERATED", "CONTRADICTED"):
        return FAKE_RED
    if result in ("REAL", "HUMAN_WRITTEN", "SUPPORTED"):
        return REAL_GREEN
    return WARN_AMBER


def generate_report(analysis_data: dict, user_data: dict) -> str:
    """
    Generate a PDF report and save it in REPORTS_DIR.
    Returns the absolute file path.
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp_str = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    file_name = f"report_analysis_{analysis_data['id']}_{timestamp_str}.pdf"
    file_path = str(REPORTS_DIR / file_name)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ──────────────────────────────────────────────────────────────
    header_style = ParagraphStyle(
        "Header",
        parent=styles["Normal"],
        fontSize=9,
        textColor=MID_GREY,
        alignment=TA_RIGHT,
    )
    org_style = ParagraphStyle(
        "Org",
        parent=styles["Normal"],
        fontSize=11,
        textColor=NAVY,
        fontName="Helvetica-Bold",
    )
    title_style = ParagraphStyle(
        "Title",
        parent=styles["Normal"],
        fontSize=20,
        textColor=NAVY,
        fontName="Helvetica-Bold",
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=MID_GREY,
        spaceAfter=12,
    )

    story.append(Paragraph("Honeyshell Technology Solutions Pvt. Ltd.", org_style))
    story.append(Paragraph("AI Deepfake &amp; Misinformation Detection System", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=ACCENT, spaceAfter=10))
    story.append(Paragraph("Analysis Report", title_style))
    story.append(Paragraph(
        f"Generated: {datetime.utcnow().strftime('%d %B %Y, %H:%M UTC')}",
        header_style,
    ))
    story.append(Spacer(1, 0.4 * cm))

    # ── Summary card ─────────────────────────────────────────────────────────
    result = analysis_data.get("result") or "N/A"
    confidence = analysis_data.get("confidence")
    conf_str = f"{confidence:.1f}%" if confidence is not None else "N/A"
    result_col = _result_color(result)

    summary_data = [
        ["Analysis ID", f"#{analysis_data['id']}",
         "Analysis Type", _type_label(analysis_data.get("analysis_type", ""))],
        ["Result", result, "Confidence", conf_str],
        ["Status", analysis_data.get("status", "N/A").upper(),
         "Analysed By", user_data.get("full_name", "N/A")],
        ["Created", _fmt_dt(analysis_data.get("created_at")),
         "User Email", user_data.get("email", "N/A")],
    ]
    summary_table = Table(summary_data, colWidths=[3.5 * cm, 5.5 * cm, 3.5 * cm, 5.5 * cm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_GREY),
        ("BACKGROUND", (0, 2), (-1, 2), LIGHT_GREY),
        ("TEXTCOLOR", (0, 0), (0, -1), MID_GREY),
        ("TEXTCOLOR", (2, 0), (2, -1), MID_GREY),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("TEXTCOLOR", (1, 1), (1, 1), result_col),
        ("FONTNAME", (1, 1), (1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (1, 1), (1, 1), 11),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 0.5 * cm))

    # ── File / Input details ──────────────────────────────────────────────────
    _section_heading(story, "Input Details")
    input_rows = []
    if analysis_data.get("file_name"):
        input_rows.append(["File Name", analysis_data["file_name"]])
        size_mb = (analysis_data.get("file_size") or 0) / 1024 / 1024
        input_rows.append(["File Size", f"{size_mb:.2f} MB"])
        input_rows.append(["File Type", analysis_data.get("file_type") or "N/A"])
    if analysis_data.get("input_text"):
        snippet = (analysis_data["input_text"] or "")[:500]
        if len(analysis_data["input_text"]) > 500:
            snippet += "…"
        input_rows.append(["Claim / Text", snippet])

    if input_rows:
        _kv_table(story, input_rows)
    else:
        story.append(Paragraph("No input details available.", _body_style()))

    story.append(Spacer(1, 0.4 * cm))

    # ── Detection result ─────────────────────────────────────────────────────
    _section_heading(story, "Detection Result")
    det_rows = [
        ["Verdict", result],
        ["Confidence", conf_str],
        ["Model Used", analysis_data.get("model_used") or "N/A"],
        ["Processing Time", f"{analysis_data.get('processing_time', 'N/A')} s"],
    ]
    extra = analysis_data.get("extra_data") or {}
    if extra.get("ai_probability") is not None:
        det_rows.append(["AI Probability", f"{extra['ai_probability']:.1f}%"])
        det_rows.append(["Human Probability", f"{extra.get('human_probability', 'N/A')}%"])
    if extra.get("fake_frame_ratio") is not None:
        det_rows.append(["Fake Frame Ratio", f"{extra['fake_frame_ratio']:.1f}%"])
        det_rows.append(["Frames Analysed", str(extra.get("frames_analysed", "N/A"))])
    _kv_table(story, det_rows)

    story.append(Spacer(1, 0.4 * cm))

    # ── Evidence (fact-check) ─────────────────────────────────────────────────
    evidence = analysis_data.get("evidence") or []
    if evidence:
        _section_heading(story, "Evidence & Sources")
        ev_header = [["#", "Title / Source", "URL", "Similarity", "Stance"]]
        ev_rows = []
        for i, ev in enumerate(evidence[:10], 1):
            sim = ev.get("similarity_score")
            sim_str = f"{sim:.2f}" if sim is not None else "N/A"
            ev_rows.append([
                str(i),
                _truncate(f"{ev.get('title', '')} ({ev.get('source', '')})", 45),
                _truncate(ev.get("url") or "", 40),
                sim_str,
                (ev.get("stance") or "N/A").upper(),
            ])
        ev_table = Table(
            ev_header + ev_rows,
            colWidths=[0.6 * cm, 5.5 * cm, 5 * cm, 1.8 * cm, 2.5 * cm],
        )
        ev_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GREY]),
            ("WORDWRAP", (0, 0), (-1, -1), True),
        ]))
        story.append(ev_table)
        story.append(Spacer(1, 0.4 * cm))

    # ── Limitations & Disclaimer ──────────────────────────────────────────────
    _section_heading(story, "Limitations & Disclaimer")
    disclaimer = (
        "This report is generated by an automated AI system for informational purposes only. "
        "Results reflect the probabilistic output of machine learning models and should not be "
        "treated as definitive legal, forensic, or journalistic proof. All verdicts require "
        "human expert review before being acted upon. Confidence scores represent model certainty, "
        "not factual truth. Honeyshell Technology Solutions Pvt. Ltd. accepts no liability for "
        "decisions made based solely on this report."
    )
    story.append(Paragraph(disclaimer, _body_style()))

    type_limits = {
        "image": ["Trained on CIFAKE dataset; performance may vary on out-of-distribution images.",
                  "High confidence does not guarantee correctness."],
        "video": ["Frame sampling may miss localised manipulation.",
                  "Audio deepfakes in the video track are not analysed."],
        "text": ["Primarily detects GPT-2 output; less reliable for newer LLMs.",
                 "Short texts under 50 words produce unreliable results."],
        "audio": ["Background noise and compression reduce reliability.",
                  "Clips under 1 second may not contain sufficient signal."],
        "fact_check": ["Evidence is retrieved from public web sources — not independently verified.",
                       "NLI stance ≠ factual proof; always consult authoritative sources."],
    }
    atype = analysis_data.get("analysis_type", "")
    limits = type_limits.get(atype, [])
    if limits:
        story.append(Spacer(1, 0.2 * cm))
        for lim in limits:
            story.append(Paragraph(f"• {lim}", _body_style()))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.6 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=MID_GREY))
    footer_style = ParagraphStyle(
        "Footer",
        parent=styles["Normal"],
        fontSize=8,
        textColor=MID_GREY,
        alignment=TA_CENTER,
    )
    story.append(Paragraph(
        "Honeyshell Technology Solutions Pvt. Ltd. | AI Deepfake &amp; Misinformation Detection System | Confidential",
        footer_style,
    ))

    doc.build(story)
    return file_path


def _section_heading(story, text):
    style = ParagraphStyle(
        "SectionHead",
        fontSize=11,
        fontName="Helvetica-Bold",
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=4,
        borderPad=2,
    )
    story.append(Paragraph(text, style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=LIGHT_GREY, spaceAfter=4))


def _kv_table(story, rows):
    table = Table(rows, colWidths=[5 * cm, 13 * cm])
    table.setStyle(TableStyle([
        ("TEXTCOLOR", (0, 0), (0, -1), MID_GREY),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT_GREY]),
    ]))
    story.append(table)


def _body_style():
    return ParagraphStyle(
        "Body",
        fontSize=9,
        textColor=TEXT,
        spaceAfter=4,
        leading=14,
    )


def _type_label(t: str) -> str:
    return {
        "image": "Image Deepfake Detection",
        "video": "Video Deepfake Detection",
        "text": "AI-Generated Text Detection",
        "audio": "Audio Deepfake Detection",
        "fact_check": "Misinformation / Fact Verification",
    }.get(t, t.replace("_", " ").title())


def _fmt_dt(dt) -> str:
    if dt is None:
        return "N/A"
    if isinstance(dt, str):
        return dt
    try:
        return dt.strftime("%d %b %Y %H:%M UTC")
    except Exception:
        return str(dt)


def _truncate(s: str, n: int) -> str:
    if s and len(s) > n:
        return s[:n - 1] + "…"
    return s or ""
