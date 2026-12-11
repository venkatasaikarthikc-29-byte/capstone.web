
"""PDF report generation for CareLens educational demonstrations."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable
)


def make_pdf(symptoms, suggestions, flags):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CareLensTitle",
        parent=styles["Title"],
        fontSize=23,
        textColor=colors.HexColor("#176B87"),
        alignment=TA_CENTER,
        spaceAfter=10
    )

    heading_style = ParagraphStyle(
        "CareLensHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#176B87"),
        spaceBefore=12,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        "CareLensBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        spaceAfter=8
    )

    warning_style = ParagraphStyle(
        "CareLensWarning",
        parent=body_style,
        textColor=colors.HexColor("#9C5700"),
        backColor=colors.HexColor("#FFF4DF"),
        borderPadding=10,
        spaceBefore=8,
        spaceAfter=12
    )

    story = [
        Paragraph("CareLens Assessment Report", title_style),
        Paragraph(
            "Student Capstone Project | Educational Demonstration",
            ParagraphStyle(
                "CareLensSubtitle",
                parent=body_style,
                alignment=TA_CENTER
            )
        ),
        Spacer(1, 12),
        HRFlowable(width="100%", color=colors.grey),
        Spacer(1, 12),
        Paragraph(
            "<b>Important Notice:</b> CareLens is an educational "
            "software demonstration. It is not a medical device, "
            "does not provide diagnoses, and is not a substitute "
            "for professional medical advice.",
            warning_style
        ),
        Paragraph("Selected Symptoms", heading_style)
    ]

    if symptoms:
        for symptom in symptoms:
            label = escape(str(symptom).replace("_", " ").title())
            story.append(Paragraph("&#8226; " + label, body_style))
    else:
        story.append(Paragraph("No symptoms selected.", body_style))

    story.append(
        Paragraph("Rule-Based Educational Guidance", heading_style)
    )

    if suggestions:
        for suggestion in suggestions:
            story.append(
                Paragraph("&#8226; " + escape(str(suggestion)), body_style)
            )
    else:
        story.append(
            Paragraph("No normal guidance was generated.", body_style)
        )

    story.append(
        Paragraph("Emergency Warning Signs", heading_style)
    )

    if flags:
        for flag in flags:
            story.append(
                Paragraph("&#8226; " + escape(str(flag)), body_style)
            )
    else:
        story.append(
            Paragraph(
                "No emergency warning signs were selected.",
                body_style
            )
        )

    story.extend([
        Spacer(1, 15),
        Paragraph(
            "<b>Healthcare Disclaimer:</b> If you may be experiencing "
            "a medical emergency, contact local emergency services "
            "or seek urgent medical care. Do not delay care to use "
            "this application.",
            warning_style
        ),
        Spacer(1, 15),
        HRFlowable(width="100%", color=colors.grey),
        Spacer(1, 8),
        Paragraph(
            "CareLens | Student Capstone Project | 2026",
            ParagraphStyle(
                "CareLensFooter",
                parent=body_style,
                alignment=TA_CENTER,
                textColor=colors.grey
            )
        )
    ])

    doc.build(story)
    buffer.seek(0)

    return buffer.getvalue()
