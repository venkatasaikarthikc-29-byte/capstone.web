"""Train a demonstration classifier on synthetic data. Not for clinical use."""
from pathlib import Path
import json
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "demo_symptoms.csv"
MODEL_DIR = ROOT / "models"
SYMPTOMS = [
    "fever", "cough", "sore_throat", "runny_nose", "sneezing",
    "itchy_eyes", "headache", "nausea", "vomiting", "diarrhea",
    "stomach_pain", "body_ache", "fatigue", "chills", "light_sensitivity",
    "dizziness", "rash", "joint_pain", "loss_of_smell", "heartburn"
]

def main():
    if not DATA.exists():
        raise SystemExit("Dataset missing. Run: python generate_dataset.py")
    df = pd.read_csv(DATA)
    X, y = df[SYMPTOMS], df["pattern_label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("classifier", RandomForestClassifier(
            n_estimators=250, random_state=42, class_weight="balanced"
        ))
    ])
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_DIR / "symptom_pattern_model.joblib")
    metrics = {
        "accuracy_on_synthetic_holdout": round(float(accuracy_score(y_test, preds)), 4),
        "classification_report": classification_report(y_test, preds, output_dict=True),
        "warning": "Metrics are from synthetic demonstration data and have no clinical meaning."
    }
    (MODEL_DIR / "training_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    print("Saved models/symptom_pattern_model.joblib")

if __name__ == "__main__":
    main()
