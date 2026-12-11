
def generate_suggestions(symptoms):
    suggestions = []

    symptom_rules = {
        "fever": "Fever selected. Monitor temperature and consider medical evaluation if it persists or worsens.",
        "cough": "Cough selected. Monitor symptoms and seek medical advice if it persists or worsens.",
        "headache": "Headache selected. Consider rest and medical evaluation if severe or persistent.",
        "fatigue": "Fatigue selected. Monitor how you feel and consider medical evaluation if it continues.",
        "nausea": "Nausea selected. Monitor symptoms and seek medical advice if severe or persistent.",
        "vomiting": "Vomiting selected. Seek medical advice if repeated or if you cannot keep fluids down.",
        "body_pain": "Body pain selected. Monitor symptoms and seek medical advice if it worsens.",
        "sore_throat": "Sore throat selected. Seek medical advice if symptoms persist or worsen."
    }

    for symptom in symptoms:
        key = symptom.lower().strip().replace(" ", "_")

        if key in symptom_rules:
            suggestions.append(symptom_rules[key])
        else:
            suggestions.append(
                f"{symptom}: Monitor this symptom and consider professional medical advice."
            )

    if not suggestions:
        suggestions.append("No symptoms were selected.")

    return suggestions
