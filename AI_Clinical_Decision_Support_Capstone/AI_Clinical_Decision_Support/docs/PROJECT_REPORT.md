# Project Report: CareLens — AI-Assisted Clinical Decision Support Demonstration

## Abstract
CareLens is a student capstone demonstrating a web-based symptom-pattern exploration workflow. It combines Streamlit, a scikit-learn Random Forest classifier, and optional Supabase authentication and persistence. The application includes a separate warning-sign screen that takes priority over model output. The classifier is trained exclusively on synthetic data and is not clinically validated; therefore, the system is an educational software prototype rather than a diagnostic product.

## Problem statement
Students need an end-to-end example showing how user input, machine learning, application logic, database persistence, and reporting can be integrated. Clinical decision support is a sensitive domain, so the prototype must make limitations visible and avoid presenting model scores as diagnoses.

## Objectives
1. Build an accessible symptom-entry interface.
2. Demonstrate a reproducible ML training pipeline.
3. Separate emergency warning-sign logic from model classification.
4. Provide optional secure user-specific history storage.
5. Generate a downloadable PDF summary.
6. Test core safety-screening logic.

## Methodology
The dataset generator creates artificial binary symptom features and illustrative pattern labels. The training script splits the data into training and holdout sets, trains a Random Forest pipeline, evaluates software-level classification metrics, and serializes the model. The Streamlit application loads the model, encodes selected symptoms, and displays the three highest model scores. Emergency warning signs bypass classification. Supabase Auth identifies users; PostgreSQL Row Level Security restricts assessment records to their owner.

## Architecture
User browser → Streamlit UI → safety screen → ML inference → result/report.
Authenticated persistence: Streamlit → Supabase Auth → PostgreSQL assessments table protected by RLS.

## Modules
- User interface and navigation
- Symptom input and encoding
- Emergency warning-sign screening
- ML training and inference
- Authentication and assessment history
- PDF export
- Automated tests

## Testing plan
Unit tests cover no-flag, single-flag, and multiple-flag behavior. Manual tests cover model loading, validation, PDF generation, authentication, persistence, and RLS isolation.

## Limitations
The data is synthetic, labels are illustrative, symptom overlap is simplified, and model scores are not calibrated. The warning-sign list is not a complete triage protocol. No clinical performance claims can be made.

## Conclusion
CareLens demonstrates a full-stack ML application workflow with an explicit safety boundary. It is suitable as a software engineering capstone demonstration only. Clinical use would require extensive clinical, privacy, security, regulatory, and independent validation.
