
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors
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

    story = []

    # TITLE
    story.append(
        Paragraph("CareLens Assessment Report", title_style)
    )

    story.append(
        Paragraph(
            "Student Capstone Project | Educational Demonstration",
            ParagraphStyle(
                "Subtitle",
                parent=body_style,
                alignment=TA_CENTER
            )
        )
    )

    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", color=colors.grey))
    story.append(Spacer(1, 12))

    # IMPORTANT NOTICE
    story.append(
        Paragraph(
            "<b>Important Notice:</b> CareLens is an educational "
            "software demonstration. It is not a medical device, "
            "does not provide diagnoses, and is not a substitute "
            "for professional medical advice.",
            warning_style
        )
    )

    # SELECTED SYMPTOMS
    story.append(
        Paragraph("Selected Symptoms", heading_style)
    )

    if symptoms:
        for symptom in symptoms:
            story.append(
                Paragraph(
                    "&#8226; " + escape(str(symptom).replace("_", " ").title()),
                    body_style
                )
            )
    else:
        story.append(
            Paragraph("No symptoms selected.", body_style)
        )

    # RULE-BASED GUIDANCE
    story.append(
        Paragraph("Rule-Based Educational Guidance", heading_style)
    )

    if suggestions:
        for suggestion in suggestions:
            story.append(
                Paragraph(
                    "&#8226; " + escape(str(suggestion)),
                    body_style
                )
            )
    else:
        story.append(
            Paragraph(
                "No normal guidance was generated.",
                body_style
            )
        )

    # EMERGENCY WARNING SIGNS
    story.append(
        Paragraph("Emergency Warning Signs", heading_style)
    )

    if flags:
        for flag in flags:
            story.append(
                Paragraph(
                    "&#8226; " + escape(str(flag)),
                    body_style
                )
            )
    else:
        story.append(
            Paragraph(
                "No emergency warning signs were selected.",
                body_style
            )
        )

    # FINAL DISCLAIMER
    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "<b>Healthcare Disclaimer:</b> If you may be experiencing "
            "a medical emergency, contact local emergency services "
            "or seek urgent medical care. Do not delay care to use "
            "this application.",
            warning_style
        )
    )

    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", color=colors.grey))
    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            "CareLens | Student Capstone Project | 2026",
            ParagraphStyle(
                "Footer",
                parent=body_style,
                alignment=TA_CENTER,
                textColor=colors.grey
            )
        )
    )

    doc.build(story)

    buffer.seek(0)

    return buffer.getvalue()
