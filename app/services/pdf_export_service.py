"""Downloadable PDF report generator (FR-31)."""

from io import BytesIO
from xml.sax.saxutils import escape

from fastapi import status

from app.core.exceptions import AppError
from app.models.entities import InterviewReport, InterviewSession


def build_report_pdf_bytes(session: InterviewSession, report: InterviewReport) -> bytes:
    """Render an InterviewReport as a clean, printable PDF document."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise AppError(
            code="PDF_EXPORT_UNAVAILABLE",
            message="PDF export requires reportlab to be installed on the server.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="InterviewAI Practice Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "H2Style",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = styles["BodyText"]

    story = [
        Paragraph("InterviewAI — Practice Interview Report", title_style),
        Paragraph(
            f"<b>Candidate:</b> {escape(session.candidate_name)} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Target Role:</b> {escape(session.target_role)}",
            body,
        ),
        Paragraph(
            f"<b>Mode:</b> {escape(session.mode.value.title())} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Overall Practice Score:</b> {float(report.overall_score):.1f} / 100 "
            f"({escape(report.score_label)})",
            body,
        ),
        Spacer(1, 0.35 * cm),
        Paragraph(f"<i>{escape(report.disclaimer)}</i>", body),
        Spacer(1, 0.4 * cm),
    ]

    # Dimension scores table
    story.append(Paragraph("Rubric Dimension Scores", h2_style))
    dim_rows = [["Dimension", "Score (%)"]]
    for key, val in report.dimension_scores.items():
        dim_rows.append([key.replace("_", " ").title(), f"{val:.1f}%"])
    dim_table = Table(dim_rows, colWidths=[11 * cm, 5 * cm])
    dim_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(dim_table)

    # Strengths, improvements, recommendations, prep plan
    for heading, items in [
        ("Key Strengths", report.strengths),
        ("Areas for Improvement", report.improvements),
        ("Suggested Practice Topics", report.recommendations),
        ("Preparation Plan", report.preparation_plan),
    ]:
        if items:
            story.append(Paragraph(heading, h2_style))
            for item in items:
                story.append(Paragraph(f"• {escape(str(item))}", body))

    # Question-by-question feedback
    if report.question_feedback:
        story.append(Paragraph("Question-by-Question Feedback", h2_style))
        for item in report.question_feedback:
            q_num = item.get("sequence_number", "")
            cat = str(item.get("category", "")).replace("_", " ").title()
            score = item.get("weighted_score", 0)
            story.append(
                Paragraph(
                    f"<b>Q{q_num} ({escape(cat)}) — {score:.1f}/100:</b> "
                    f"{escape(str(item.get('question_text', '')))}",
                    body,
                )
            )
            story.append(Paragraph(f"<b>Feedback:</b> {escape(str(item.get('feedback', '')))}", body))
            story.append(Spacer(1, 0.2 * cm))

    doc.build(story)
    return buffer.getvalue()
