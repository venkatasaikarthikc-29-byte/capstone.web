
"""Emergency warning-sign screening for the CareLens demo."""

RED_FLAGS = {
    "chest_pain": "Chest pain",
    "breathing_difficulty": "Difficulty breathing",
    "confusion": "New confusion",
    "fainting": "Fainting or loss of consciousness",
    "severe_bleeding": "Severe bleeding",
    "seizure": "Seizure",
    "sudden_weakness": "Sudden weakness or difficulty speaking",
    "severe_allergic_swelling": "Severe swelling of face, lips or tongue"
}


def emergency_flags(selected):
    """Return the labels for selected emergency warning signs."""
    selected = set(selected or [])
    return [
        label
        for key, label in RED_FLAGS.items()
        if key in selected
    ]
