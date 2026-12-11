"""
Creates a SYNTHETIC demonstration dataset.
It is not clinical evidence and must never be used for diagnosis or treatment.
Replace it with appropriately licensed, clinician-reviewed data before research use.
"""
from pathlib import Path
import csv
import random

random.seed(42)

SYMPTOMS = [
    "fever", "cough", "sore_throat", "runny_nose", "sneezing",
    "itchy_eyes", "headache", "nausea", "vomiting", "diarrhea",
    "stomach_pain", "body_ache", "fatigue", "chills", "light_sensitivity",
    "dizziness", "rash", "joint_pain", "loss_of_smell", "heartburn"
]

# Artificial symptom patterns for software demonstration only.
PATTERNS = {
    "Cold-like pattern": ["cough", "sore_throat", "runny_nose", "sneezing"],
    "Flu-like pattern": ["fever", "cough", "body_ache", "fatigue", "chills", "headache"],
    "Allergy-like pattern": ["sneezing", "runny_nose", "itchy_eyes", "rash"],
    "Migraine-like pattern": ["headache", "nausea", "light_sensitivity", "dizziness"],
    "Gastrointestinal pattern": ["nausea", "vomiting", "diarrhea", "stomach_pain"],
    "Reflux-like pattern": ["heartburn", "nausea", "stomach_pain"],
    "General viral-like pattern": ["fever", "fatigue", "body_ache", "headache", "chills"],
    "Joint-pain pattern": ["joint_pain", "fatigue", "body_ache"],
}

def make_rows(n=800):
    rows = []
    labels = list(PATTERNS)
    for _ in range(n):
        label = random.choice(labels)
        core = set(PATTERNS[label])
        row = {}
        for symptom in SYMPTOMS:
            if symptom in core:
                present = random.random() < 0.78
            else:
                present = random.random() < 0.07
            row[symptom] = int(present)
        # Add occasional noise so the exercise is not perfectly separable.
        rows.append({**row, "pattern_label": label})
    return rows

if __name__ == "__main__":
    out = Path(__file__).parent / "data" / "demo_symptoms.csv"
    out.parent.mkdir(exist_ok=True)
    rows = make_rows()
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Created {len(rows)} synthetic rows at {out}")
    print("WARNING: synthetic demo data; not suitable for clinical use.")
