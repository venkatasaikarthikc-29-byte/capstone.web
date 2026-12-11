from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def make_pdf(symptoms, suggestions, flags):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Preliminary Symptom Pattern Assessment", styles["Title"]),
        Spacer(1, 12),
        Paragraph("<b>Important:</b> Educational software demonstration only. "
                  "Not a diagnosis, medical advice, or a substitute for a clinician.", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph("<b>Selected symptoms:</b> " + ", ".join(symptoms or ["None"]), styles["BodyText"]),
        Spacer(1, 12),
        Paragraph("<b>Model pattern suggestions:</b>", styles["Heading2"])
    ]
    for name, score in suggestions:
        story.append(Paragraph(f"• {name}: demonstration model score {score:.1%}", styles["BodyText"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("<b>Emergency warning signs selected:</b> " +
                           (", ".join(flags) if flags else "None selected"), styles["BodyText"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("If you may be experiencing an emergency, contact local emergency services "
                           "or seek urgent medical care. Do not delay care to use this application.",
                           styles["BodyText"]))
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
