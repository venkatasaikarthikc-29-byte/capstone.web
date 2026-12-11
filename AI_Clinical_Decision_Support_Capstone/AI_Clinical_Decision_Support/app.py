import os
from pathlib import Path
import joblib
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from safety import emergency_flags, RED_FLAGS
from report import make_pdf
from supabase_client import get_supabase, save_assessment, get_history

load_dotenv()
ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "models" / "symptom_pattern_model.joblib"

st.set_page_config(page_title="CareLens | Clinical Decision Support Demo",
                   page_icon="🩺", layout="wide")

SYMPTOMS = [
    "fever", "cough", "sore_throat", "runny_nose", "sneezing", "itchy_eyes",
    "headache", "nausea", "vomiting", "diarrhea", "stomach_pain", "body_ache",
    "fatigue", "chills", "light_sensitivity", "dizziness", "rash", "joint_pain",
    "loss_of_smell", "heartburn"
]
SYMPTOM_LABELS = {
    s: s.replace("_", " ").title() for s in SYMPTOMS
}
st.markdown("""
<style>
.stApp {background: #f5f7fb;}
.block-container {padding-top: 1.5rem; max-width: 1250px;}
.hero {padding: 1.5rem 1.8rem; border-radius: 18px;
       background: linear-gradient(120deg,#102a43,#176b87); color: white; margin-bottom: 1rem;}
.hero h1 {color:white; margin:0;}
.hero p {color:#e1f2f7; margin:.4rem 0 0 0;}
div[data-testid="stMetric"] {background:white; border:1px solid #e5eaf0;
 border-radius:14px; padding:14px;}
div.stButton > button {border-radius:10px; font-weight:600;}
.warning-note {background:#fff4df; padding:14px; border-left:5px solid #e6a23c;
 border-radius:8px; color:#5d4515;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<h1>🩺 CareLens</h1>
<p>AI-assisted symptom pattern exploration · Student capstone demonstration</p>
</div>
""", unsafe_allow_html=True)

st.warning(
    "EDUCATIONAL DEMO ONLY — This application is not a medical device and cannot diagnose, "
    "rule out, or treat disease. Its model is trained on synthetic data and is not clinically "
    "validated. Do not use its output to make healthcare decisions."
)

@st.cache_resource
def load_model():
    if MODEL_PATH.exists():
        return joblib.load(MODEL_PATH)
    return None

model = load_model()
supabase = get_supabase()

if "user" not in st.session_state:
    st.session_state.user = None
if "last_result" not in st.session_state:
    st.session_state.last_result = None

with st.sidebar:
    st.title("CareLens Menu")
    if supabase is None:
        st.info("Supabase is not configured. Local demo mode is available.")
    elif st.session_state.user is None:
        st.subheader("Account")
        auth_mode = st.radio("Choose", ["Login", "Sign up"])
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button(auth_mode, use_container_width=True):
            try:
                if auth_mode == "Sign up":
                    response = supabase.auth.sign_up({"email": email, "password": password})
                else:
                    response = supabase.auth.sign_in_with_password({"email": email, "password": password})
                if response.user:
                    st.session_state.user = response.user
                    st.success("Account action completed. If email confirmation is enabled, confirm your email.")
                    st.rerun()
            except Exception as e:
                st.error(f"Authentication failed: {e}")
    else:
        st.success(f"Signed in: {st.session_state.user.email}")
        if st.button("Log out", use_container_width=True):
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            st.session_state.user = None
            st.rerun()
    page = st.radio("Navigate", ["Symptom Checker", "Assessment History", "About Project"])

if page == "Symptom Checker":
    st.subheader("1. Select symptoms")
    st.caption("Select only symptoms you are currently experiencing. This list is intentionally limited for the demo.")
    selected_labels = st.multiselect(
        "Symptoms",
        options=[SYMPTOM_LABELS[s] for s in SYMPTOMS],
        help="This is a demonstration input, not a complete clinical history."
    )
    selected = [s for s in SYMPTOMS if SYMPTOM_LABELS[s] in selected_labels]

    st.subheader("2. Emergency warning-sign screen")
    st.markdown(
        "If any of the following are happening now, seek emergency medical help immediately. "
        "Do not wait for a model result."
    )
    red_selected = st.multiselect(
        "Select any warning signs present",
        options=list(RED_FLAGS.keys()),
        format_func=lambda x: RED_FLAGS[x]
    )
    flags = emergency_flags(red_selected)

    if flags:
        st.error("Potential emergency warning sign(s) selected: " + ", ".join(flags) +
                 ". Seek emergency care now or contact local emergency services.")
    st.divider()

    if st.button("Analyze selected symptoms", type="primary", use_container_width=True):
        if flags:
            st.session_state.last_result = {"symptoms": selected, "suggestions": [], "flags": flags}
            st.error("Assessment stopped: emergency warning signs take priority over model output.")
        elif not selected:
            st.warning("Please select at least one symptom.")
        elif model is None:
            st.error("ML model not found. Run `python generate_dataset.py` and `python train_model.py` first.")
        else:
            row = pd.DataFrame([[int(s in selected) for s in SYMPTOMS]], columns=SYMPTOMS)
            probs = model.predict_proba(row)[0]
            classes = model.named_steps["classifier"].classes_
            ranked = sorted(zip(classes, probs), key=lambda x: x[1], reverse=True)[:3]
            st.session_state.last_result = {
                "symptoms": selected,
                "suggestions": [(str(a), float(b)) for a, b in ranked],
                "flags": []
            }
            if supabase is not None and st.session_state.user is not None:
                try:
                    save_assessment(supabase, st.session_state.user.id, selected,
                                    [{"pattern": a, "score": float(b)} for a, b in ranked], [])
                    st.success("Assessment saved to your account.")
                except Exception as e:
                    st.warning(f"Could not save assessment: {e}")

    result = st.session_state.last_result
    if result:
        st.subheader("3. Assessment output")
        if result["flags"]:
            st.error("No model suggestions were generated because warning signs were selected.")
        elif result["suggestions"]:
            st.info("These are synthetic-data model pattern scores, not disease probabilities or diagnoses.")
            for name, score in result["suggestions"]:
                st.write(f"**{name}**")
                st.progress(min(max(score, 0.0), 1.0))
                st.caption(f"Demonstration model score: {score:.1%}")
            st.markdown("**Selected symptom inputs:** " + ", ".join(
                SYMPTOM_LABELS[s] for s in result["symptoms"]
            ))
            st.markdown(
                '<div class="warning-note"><b>Next step:</b> Discuss persistent, worsening, '
                'or concerning symptoms with a qualified healthcare professional.</div>',
                unsafe_allow_html=True
            )
        pdf = make_pdf(result["symptoms"], result["suggestions"], result["flags"])
        st.download_button("Download assessment PDF", pdf,
                           file_name="carelens_assessment.pdf", mime="application/pdf")

elif page == "Assessment History":
    st.subheader("Saved assessment history")
    if supabase is None or st.session_state.user is None:
        st.info("Sign in with a configured Supabase project to view saved history. Local demo mode does not persist records.")
    else:
        try:
            records = get_history(supabase, st.session_state.user.id)
            if records:
                for item in records:
                    with st.expander(f"Assessment · {item.get('created_at', '')}"):
                        st.write("Symptoms:", ", ".join(item.get("symptoms") or []))
                        st.write("Suggestions:", item.get("suggestions") or [])
                        st.write("Warning signs:", item.get("emergency_flags") or [])
            else:
                st.info("No saved assessments yet.")
        except Exception as e:
            st.error(f"Could not load history: {e}")

else:
    st.subheader("About CareLens")
    st.markdown("""
**Project objective:** Demonstrate how a Streamlit application can connect a machine-learning
classification workflow with user accounts and a PostgreSQL-backed assessment history.

**Model:** Random Forest classifier trained on a generated synthetic dataset. Its labels represent
illustrative symptom-pattern groups, not validated disease diagnoses.

**Limitations:** The symptom list is incomplete; symptoms overlap across many conditions; synthetic
training data does not represent real-world patients; model scores are not calibrated probabilities;
and no clinician has validated this tool.

**Privacy:** Do not enter real patient-identifying information. Use only test accounts and synthetic
records for the capstone demonstration.
""")
    st.markdown("**Emergency help:** If someone has severe or rapidly worsening symptoms, contact local emergency services or go to the nearest emergency department.")
