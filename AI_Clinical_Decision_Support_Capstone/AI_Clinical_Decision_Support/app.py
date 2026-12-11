
from pathlib import Path
import streamlit as st

from safety import emergency_flags, RED_FLAGS
from report import make_pdf
from rule_engine import generate_suggestions

from supabase_client import (
    get_supabase,
    restore_session,
    save_assessment,
    get_history
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="CareLens | Student Capstone",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# SYMPTOMS
# =====================================================

SYMPTOMS = [
    "fever", "cough", "sore_throat", "runny_nose",
    "sneezing", "itchy_eyes", "headache", "nausea",
    "vomiting", "diarrhea", "stomach_pain", "body_ache",
    "fatigue", "chills", "light_sensitivity", "dizziness",
    "rash", "joint_pain", "loss_of_smell", "heartburn"
]

SYMPTOM_LABELS = {
    symptom: symptom.replace("_", " ").title()
    for symptom in SYMPTOMS
}


# =====================================================
# SESSION STATE
# =====================================================

defaults = {
    "user_id": None,
    "user_email": None,
    "access_token": None,
    "refresh_token": None,
    "last_result": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #f5f7fb;
}

.block-container {
    padding-top: 1.5rem;
    max-width: 1250px;
}

.hero {
    padding: 30px;
    border-radius: 18px;
    background: linear-gradient(120deg, #102a43, #176b87);
    color: white;
    margin-bottom: 20px;
}

.hero h1 {
    color: white;
    font-size: 38px;
    margin: 0;
}

.hero p {
    color: #e1f2f7;
    margin-top: 8px;
    font-size: 16px;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e5eaf0;
    border-radius: 14px;
    padding: 14px;
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
}

.warning-note {
    background: #fff4df;
    padding: 14px;
    border-left: 5px solid #e6a23c;
    border-radius: 8px;
    color: #5d4515;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================

st.markdown("""
<div class="hero">
    <h1>🩺 CareLens</h1>
    <p>
        Rule-based symptom guidance ·
        Student capstone demonstration
    </p>
</div>
""", unsafe_allow_html=True)

st.warning(
    "EDUCATIONAL DEMO ONLY — CareLens is not a medical device. "
    "It cannot diagnose, rule out, or treat disease. "
    "Its predefined rules provide general educational messages only. "
    "Never use its output to make healthcare decisions."
)


# =====================================================
# SUPABASE CONNECTION
# =====================================================

supabase = get_supabase()

if supabase is not None:
    if (
        st.session_state.access_token
        and st.session_state.refresh_token
    ):
        try:
            restored_session = restore_session(
                supabase,
                st.session_state.access_token,
                st.session_state.refresh_token
            )

            if restored_session:
                st.session_state.user_id = restored_session.user.id
                st.session_state.user_email = restored_session.user.email
                st.session_state.access_token = restored_session.access_token
                st.session_state.refresh_token = restored_session.refresh_token
            else:
                st.session_state.user_id = None
                st.session_state.user_email = None
                st.session_state.access_token = None
                st.session_state.refresh_token = None

        except Exception:
            st.session_state.user_id = None
            st.session_state.user_email = None
            st.session_state.access_token = None
            st.session_state.refresh_token = None


# =====================================================
# AUTHENTICATION HELPERS
# =====================================================

def save_login_session(response):
    """Store the authenticated user's session."""

    if not response.user or not response.session:
        return False

    st.session_state.user_id = response.user.id
    st.session_state.user_email = response.user.email
    st.session_state.access_token = response.session.access_token
    st.session_state.refresh_token = response.session.refresh_token

    return True


def logout():
    """Sign out and clear local session state."""

    try:
        if supabase is not None:
            supabase.auth.sign_out()
    except Exception:
        pass

    st.session_state.user_id = None
    st.session_state.user_email = None
    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.session_state.last_result = None

    st.rerun()


# =====================================================
# SIDEBAR AND LOGIN
# =====================================================

with st.sidebar:

    st.title("🩺 CareLens Menu")

    if supabase is None:

        st.error(
            "Supabase is not configured. "
            "Assessment history and database saving are unavailable."
        )

    elif st.session_state.user_id is None:

        st.subheader("Account Login")

        auth_mode = st.radio(
            "Select account action",
            ["Login", "Sign up"]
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

            submitted = st.form_submit_button(
                auth_mode,
                use_container_width=True
            )

        if submitted:

            if not email.strip() or not password:
                st.error("Please enter both email and password.")

            elif auth_mode == "Sign up" and len(password) < 6:
                st.error("Password must contain at least 6 characters.")

            else:
                try:

                    if auth_mode == "Sign up":

                        response = supabase.auth.sign_up({
                            "email": email.strip(),
                            "password": password
                        })

                        if response.session:
                            if save_login_session(response):
                                st.success("Account created and logged in!")
                                st.rerun()

                        elif response.user:
                            st.success(
                                "Account created. Check your email "
                                "for the confirmation link. "
                                "After verification, return and log in."
                            )

                        else:
                            st.error("Account creation was unsuccessful.")

                    else:

                        response = supabase.auth.sign_in_with_password({
                            "email": email.strip(),
                            "password": password
                        })

                        if save_login_session(response):
                            st.success("Login successful!")
                            st.rerun()

                        else:
                            st.error(
                                "Login unsuccessful. "
                                "Please check your account credentials."
                            )

                except Exception as e:

                    error_message = str(e).lower()

                    if "invalid login credentials" in error_message:
                        st.error(
                            "Invalid email or password. "
                            "Check your credentials and email verification."
                        )

                    elif "email not confirmed" in error_message:
                        st.error(
                            "Please verify your email before logging in."
                        )

                    else:
                        st.error(f"Authentication error: {e}")

    else:

        st.success("Account connected")

        st.write(
            f"Logged in as: {st.session_state.user_email}"
        )

        if st.button("Logout", use_container_width=True):
            logout()

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Symptom Checker",
            "Assessment History",
            "About Project"
        ]
    )


# =====================================================
# SYMPTOM CHECKER
# =====================================================

if page == "Symptom Checker":

    st.subheader("1. Select symptoms")

    st.caption(
        "Select only symptoms you are currently experiencing. "
        "This limited list is intended for software demonstration."
    )

    selected_labels = st.multiselect(
        "Choose symptoms",
        options=[
            SYMPTOM_LABELS[s]
            for s in SYMPTOMS
        ]
    )

    selected = [
        s for s in SYMPTOMS
        if SYMPTOM_LABELS[s] in selected_labels
    ]

    st.divider()

    # -------------------------------------------------
    # EMERGENCY WARNING SCREEN
    # -------------------------------------------------

    st.subheader("2. Emergency warning-sign screen")

    st.markdown(
        "If any of the following are happening now, "
        "seek emergency medical help immediately. "
        "Do not wait for an application result."
    )

    red_selected = st.multiselect(
        "Select any warning signs present",
        options=list(RED_FLAGS.keys()),
        format_func=lambda x: RED_FLAGS[x]
    )

    flags = emergency_flags(red_selected)

    if flags:
        st.error(
            "Potential emergency warning signs selected: "
            + ", ".join(flags)
            + ". Seek emergency care now or contact local emergency services."
        )

    st.divider()

    # -------------------------------------------------
    # RULE-BASED ASSESSMENT
    # -------------------------------------------------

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
                "Assessment stopped: emergency warning signs "
                "take priority over normal guidance."
            )

        elif not selected:

            st.warning("Please select at least one symptom.")

        else:

            try:

                # Generate rule-based educational guidance
                suggestions = generate_suggestions(selected)

                st.session_state.last_result = {
                    "symptoms": selected,
                    "suggestions": suggestions,
                    "flags": []
                }

                # -------------------------------------
                # SAVE TO SUPABASE
                # -------------------------------------

                if supabase is None:

                    st.warning(
                        "Assessment completed, but Supabase is not "
                        "configured. This record was not saved."
                    )

                elif st.session_state.user_id is None:

                    st.warning(
                        "Assessment completed, but you are not logged in. "
                        "Please log in to save this assessment."
                    )

                else:

                    try:

                        save_assessment(
                            supabase,
                            st.session_state.user_id,
                            selected,
                            suggestions,
                            []
                        )

                        st.success(
                            "Assessment saved successfully to Supabase!"
                        )

                    except Exception as e:

                        st.error(
                            f"Assessment could not be saved: {e}"
                        )

                st.success(
                    "Rule-based demonstration completed!"
                )

            except Exception as e:

                st.error(f"Assessment error: {e}")

    # -------------------------------------------------
    # ASSESSMENT OUTPUT
    # -------------------------------------------------

    result = st.session_state.last_result

    if result:

        st.divider()
        st.subheader("3. Assessment Output")

        if result["flags"]:

            st.error(
                "No normal guidance was generated because "
                "emergency warning signs were selected."
            )

            st.write("Warning signs:", ", ".join(result["flags"]))

        elif result["suggestions"]:

            st.info(
                "These messages are generated using predefined rules. "
                "They are not ML predictions, diagnoses, or disease probabilities."
            )

            for suggestion in result["suggestions"]:
                st.write("•", suggestion)

            st.markdown(
                "**Selected symptom inputs:** "
                + ", ".join(
                    SYMPTOM_LABELS[s]
                    for s in result["symptoms"]
                )
            )

            st.markdown("""
            <div class="warning-note">
                <b>Important:</b> This application is not clinically
                validated. Discuss persistent, worsening, or concerning
                symptoms with a qualified healthcare professional.
            </div>
            """, unsafe_allow_html=True)

        # ---------------------------------------------
        # PDF REPORT
        # ---------------------------------------------

        try:

            pdf = make_pdf(
                result["symptoms"],
                result["suggestions"],
                result["flags"]
            )

            st.download_button(
                "📄 Download Assessment PDF",
                data=pdf,
                file_name="carelens_assessment.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        except Exception as e:

            st.warning(f"PDF generation failed: {e}")


# =====================================================
# ASSESSMENT HISTORY
# =====================================================

elif page == "Assessment History":

    st.subheader("Assessment History")

    if supabase is None:

        st.info(
            "Configure Supabase to enable persistent assessment history."
        )

    elif st.session_state.user_id is None:

        st.info(
            "Please log in to view your saved assessment history."
        )

    else:

        try:

            records = get_history(
                supabase,
                st.session_state.user_id
            )

            if records:

                st.success(
                    f"{len(records)} assessment record(s) found."
                )

                for item in records:

                    with st.expander(
                        f"Assessment · {item.get('created_at', '')}"
                    ):

                        st.write(
                            "Symptoms:",
                            ", ".join(item.get("symptoms") or [])
                        )

                        st.write(
                            "Guidance:",
                            item.get("suggestions") or []
                        )

                        st.write(
                            "Emergency warning signs:",
                            item.get("emergency_flags") or []
                        )

            else:

                st.info("No saved assessments found.")

        except Exception as e:

            st.error(
                f"Could not load assessment history: {e}"
            )


# =====================================================
# ABOUT PROJECT
# =====================================================

else:

    st.subheader("About CareLens")

    st.markdown("""
### Project Overview

CareLens is a student capstone demonstration built
using Python, Streamlit and Supabase.

### Technology Stack

- Python
- Streamlit
- Rule-Based Guidance Engine
- Supabase Authentication
- Supabase PostgreSQL
- ReportLab PDF Generation

### Assessment Method

The application uses predefined rules to display
general educational messages based on selected symptoms.

It does not use machine learning or predict diseases.

### Limitations

- The rules are for demonstration only.
- The symptom list is incomplete.
- The application cannot diagnose or treat diseases.
- Its messages are not clinically validated.

### Privacy

Do not enter real patient-identifying information.
Use synthetic demonstration records and test accounts.

### Emergency Notice

If someone experiences severe or rapidly worsening symptoms,
contact local emergency services or visit the nearest emergency department.
""")

    st.info(
        "CareLens is an educational software demonstration, "
        "not a medical device."
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "© 2026 CareLens | Student Capstone Project | "
    "Educational Demonstration Only"
)
