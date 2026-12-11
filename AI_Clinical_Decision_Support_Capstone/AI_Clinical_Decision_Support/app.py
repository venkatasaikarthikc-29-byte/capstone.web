
import streamlit as st

from safety import emergency_flags, RED_FLAGS
from rule_engine import generate_suggestions
from report import make_pdf
from supabase_client import (
    get_supabase,
    restore_session,
    save_assessment,
    get_history
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CareLens",
    page_icon="🩺",
    layout="wide"
)


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
.stApp {
    background: #f5f8fc;
}

.block-container {
    max-width: 1150px;
    padding-top: 2rem;
}

.hero {
    background: linear-gradient(120deg, #123b5d, #176b87);
    color: white;
    padding: 28px;
    border-radius: 16px;
    margin-bottom: 20px;
}

.hero h1 {
    color: white;
    font-size: 2.3rem;
}

.hero p {
    color: #e6f3fa;
    font-size: 1rem;
}

.notice {
    background: #fff4df;
    color: #704500;
    border-left: 5px solid #e6a23c;
    padding: 15px;
    border-radius: 8px;
    margin-bottom: 18px;
}

.result-card {
    background: white;
    padding: 16px;
    border-radius: 10px;
    border: 1px solid #e1e8f0;
    margin-bottom: 12px;
}

.small-muted {
    color: #64748b;
    font-size: 0.9rem;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

DEFAULTS = {
    "user_id": None,
    "user_email": None,
    "access_token": None,
    "refresh_token": None,
    "last_result": None,
    "auth_message": None
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# SUPABASE CONNECTION AND SESSION RESTORE
# ==========================================

supabase = get_supabase()

if (
    supabase is not None
    and st.session_state.access_token
    and st.session_state.refresh_token
):
    restored = restore_session(
        supabase,
        st.session_state.access_token,
        st.session_state.refresh_token
    )

    if restored and restored.user:
        st.session_state.user_id = str(restored.user.id)
        st.session_state.user_email = restored.user.email
        if restored.access_token:
            st.session_state.access_token = restored.access_token
        if restored.refresh_token:
            st.session_state.refresh_token = restored.refresh_token
    else:
        st.session_state.user_id = None
        st.session_state.user_email = None
        st.session_state.access_token = None
        st.session_state.refresh_token = None


# ==========================================
# AUTHENTICATION HELPERS
# ==========================================

def store_login_session(auth_response):
    """Store tokens and user details after successful login."""

    session = getattr(auth_response, "session", None)
    user = getattr(auth_response, "user", None)

    if session is None or user is None:
        return False

    st.session_state.user_id = str(user.id)
    st.session_state.user_email = user.email
    st.session_state.access_token = session.access_token
    st.session_state.refresh_token = session.refresh_token

    return True


def logout():
    """Clear the local login session."""

    try:
        if supabase is not None:
            supabase.auth.sign_out()
    except Exception:
        pass

    for key, value in DEFAULTS.items():
        st.session_state[key] = value

    st.rerun()


# ==========================================
# HEADER
# ==========================================

st.markdown("""
<div class="hero">
    <h1>🩺 CareLens</h1>
    <p>Rule-based symptom guidance · Student capstone demonstration</p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="notice">
<b>EDUCATIONAL DEMO ONLY</b> — CareLens is not a medical device.
It cannot diagnose, rule out, or treat disease. Its predefined
rules provide general educational messages only. Never use its
output to make healthcare decisions.
</div>
""", unsafe_allow_html=True)


# ==========================================
# CHECK SUPABASE CONNECTION
# ==========================================

if supabase is None:
    st.error(
        "Supabase connection is unavailable. "
        "Check your Streamlit Cloud Secrets."
    )
    st.stop()


# ==========================================
# LOGIN / SIGNUP PAGE
# ==========================================

if not st.session_state.user_id:

    st.subheader("🔐 Account Access")

    auth_mode = st.radio(
        "Choose an option",
        ["Login", "Create Account"],
        horizontal=True
    )

    with st.form("authentication_form"):
        email = st.text_input(
            "Email address",
            placeholder="Enter your email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        submit = st.form_submit_button(
            "Continue",
            use_container_width=True,
            type="primary"
        )

    if submit:
        if not email.strip() or not password:
            st.warning("Please enter both email and password.")

        else:
            try:
                if auth_mode == "Login":
                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if store_login_session(response):
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error(
                            "Login response did not contain a session. "
                            "Please check your email confirmation and account."
                        )

                else:
                    response = supabase.auth.sign_up({
                        "email": email.strip(),
                        "password": password
                    })

                    if store_login_session(response):
                        st.success("Account created and logged in!")
                        st.rerun()
                    else:
                        st.info(
                            "Account creation submitted. "
                            "If email confirmation is enabled, verify your "
                            "email first, then return here and log in."
                        )

            except Exception as e:
                st.error(f"Authentication failed: {e}")

    st.stop()


# ==========================================
# LOGGED-IN USER MENU
# ==========================================

st.sidebar.title("🩺 CareLens Menu")

st.sidebar.success("Account connected")

st.sidebar.write(
    f"Logged in as: {st.session_state.user_email}"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Symptom Checker",
        "Assessment History",
        "About Project"
    ]
)

if st.sidebar.button("Logout", use_container_width=True):
    logout()


# ==========================================
# SYMPTOM CHECKER
# ==========================================

if page == "Symptom Checker":

    st.title("🩺 CareLens")
    st.caption(
        "Rule-based symptom guidance · Student capstone demonstration"
    )

    st.subheader("1. Select symptoms")

    st.write(
        "Select only symptoms you are currently experiencing. "
        "This limited list is intended for software demonstration."
    )

    SYMPTOMS = [
        "fever",
        "cough",
        "sore_throat",
        "runny_nose",
        "sneezing",
        "itchy_eyes",
        "headache",
        "nausea",
        "vomiting",
        "diarrhea",
        "stomach_pain",
        "body_ache",
        "fatigue",
        "chills",
        "light_sensitivity",
        "dizziness",
        "rash",
        "joint_pain",
        "loss_of_smell",
        "heartburn"
    ]

    selected = st.multiselect(
        "Choose your current symptoms",
        options=SYMPTOMS,
        format_func=lambda x: x.replace("_", " ").title()
    )

    st.divider()

    # --------------------------------------
    # EMERGENCY SCREENING
    # --------------------------------------

    st.subheader("2. Emergency warning-sign screen")

    st.error(
        "If any of the following are happening now, seek emergency "
        "medical help immediately. Do not wait for an application result."
    )

    selected_emergency_keys = st.multiselect(
        "Select any warning signs that are happening now",
        options=list(RED_FLAGS.keys()),
        format_func=lambda x: RED_FLAGS[x]
    )

    flags = emergency_flags(selected_emergency_keys)

    st.divider()

    # --------------------------------------
    # ANALYSIS BUTTON
    # --------------------------------------

    st.subheader("3. Assessment")

    if st.button(
        "Analyze Selected Symptoms",
        type="primary",
        use_container_width=True
    ):

        if flags:
            st.session_state.last_result = {
                "symptoms": selected,
                "suggestions": [],
                "flags": flags
            }

            st.error(
                "Emergency warning signs selected. "
                "Normal symptom guidance has been stopped. "
                "Seek emergency medical help immediately."
            )

        elif not selected:
            st.warning("Please select at least one symptom.")

        else:
            suggestions = generate_suggestions(selected)

            st.session_state.last_result = {
                "symptoms": selected,
                "suggestions": suggestions,
                "flags": []
            }

            try:
                saved_records = save_assessment(
                    supabase,
                    st.session_state.user_id,
                    selected,
                    suggestions,
                    []
                )

                if saved_records:
                    st.success(
                        "Assessment saved successfully to Supabase!"
                    )

            except Exception as e:
                st.error(f"Assessment could not be saved: {e}")

            st.success("Rule-based assessment completed!")

    # --------------------------------------
    # DISPLAY LATEST RESULT
    # --------------------------------------

    result = st.session_state.last_result

    if result:

        st.divider()
        st.subheader("Assessment Output")

        if result["flags"]:
            st.error(
                "Emergency warning signs were selected. "
                "CareLens has stopped normal guidance. "
                "Seek emergency medical help immediately."
            )

            for flag in result["flags"]:
                st.write(f"⚠️ {flag}")

        else:
            st.info(
                "These messages are generated using predefined rules. "
                "They are not ML predictions, diagnoses, or disease probabilities."
            )

            for suggestion in result["suggestions"]:
                st.markdown(f"- {suggestion}")

        readable_symptoms = [
            str(x).replace("_", " ").title()
            for x in result["symptoms"]
        ]

        st.markdown(
            "**Selected symptom inputs:** "
            + (", ".join(readable_symptoms) if readable_symptoms else "None")
        )

        st.warning(
            "This application is not clinically validated. Discuss "
            "persistent, worsening, or concerning symptoms with a "
            "qualified healthcare professional."
        )

        # ----------------------------------
        # PDF DOWNLOAD
        # ----------------------------------

        try:
            pdf_data = make_pdf(
                result["symptoms"],
                result["suggestions"],
                result["flags"]
            )

            st.download_button(
                label="📄 Download Assessment Report",
                data=pdf_data,
                file_name="CareLens_Assessment_Report.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        except Exception as e:
            st.error(f"PDF generation failed: {e}")


# ==========================================
# ASSESSMENT HISTORY
# ==========================================

elif page == "Assessment History":

    st.title("📋 Assessment History")

    st.write(
        "Your latest saved assessments are displayed below."
    )

    try:
        history = get_history(
            supabase,
            st.session_state.user_id
        )

        if not history:
            st.info("No saved assessments found.")

        else:
            st.success(
                f"{len(history)} saved assessment(s) found."
            )

            for index, record in enumerate(history, start=1):

                created_at = record.get("created_at", "Date unavailable")

                with st.expander(
                    f"Assessment {index} · {created_at}",
                    expanded=(index == 1)
                ):

                    symptoms = record.get("symptoms") or []
                    suggestions = record.get("suggestions") or []
                    flags = record.get("emergency_flags") or []

                    st.markdown("**Selected Symptoms**")

                    if symptoms:
                        for symptom in symptoms:
                            st.write(
                                "• " + str(symptom).replace("_", " ").title()
                            )
                    else:
                        st.write("No symptoms recorded.")

                    st.markdown("**Educational Guidance**")

                    if suggestions:
                        for suggestion in suggestions:
                            if isinstance(suggestion, dict):
                                suggestion = suggestion.get(
                                    "message",
                                    str(suggestion)
                                )
                            st.write(f"• {suggestion}")
                    else:
                        st.write("No normal guidance recorded.")

                    st.markdown("**Emergency Warning Signs**")

                    if flags:
                        for flag in flags:
                            st.write(f"⚠️ {flag}")
                    else:
                        st.write("None selected.")

    except Exception as e:
        st.error(f"Could not load assessment history: {e}")


# ==========================================
# ABOUT PROJECT
# ==========================================

elif page == "About Project":

    st.title("ℹ️ About CareLens")

    st.markdown("""
    ### Project Overview

    CareLens is a student capstone educational software demonstration
    that shows a simple rule-based symptom guidance workflow.

    ### Technologies Used

    - Python
    - Streamlit
    - Supabase Authentication
    - Supabase PostgreSQL
    - ReportLab PDF generation

    ### Main Features

    - User registration and login
    - Symptom selection
    - Emergency warning-sign screening
    - Predefined rule-based educational messages
    - Assessment storage in Supabase
    - Personal assessment history
    - PDF report download

    ### System Limitations

    CareLens does not use a trained ML model. It does not diagnose,
    predict diseases, estimate disease probabilities, or recommend
    treatment. It is not clinically validated and must not be used
    to make healthcare decisions.
    """)


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    "<div style='text-align:center;color:#64748b;'>"
    "© 2026 CareLens | Student Capstone Project | "
    "Educational Demonstration Only"
    "</div>",
    unsafe_allow_html=True
)
