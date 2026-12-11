
def generate_suggestions(symptoms):
    """
    Generate general educational messages from selected symptoms.

    This is a rule-based demonstration, not a diagnostic system.
    """

    suggestions = []

    for symptom in symptoms:

        label = symptom.replace("_", " ").title()

        message = (
            f"{label}: You selected this symptom. "
            "CareLens cannot determine its cause. "
            "Monitor how you feel and seek advice from "
            "a qualified healthcare professional if it "
            "persists, worsens, or concerns you."
        )

        suggestions.append(message)

    if not suggestions:
        suggestions.append("No symptoms were selected.")

    return suggestions
