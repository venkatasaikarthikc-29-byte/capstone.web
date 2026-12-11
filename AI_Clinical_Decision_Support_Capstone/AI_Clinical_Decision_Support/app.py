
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
    page_title="CareLens | Health Dashboard",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# PREMIUM DARK NAVY + TEAL THEME
# ==========================================

st.markdown("""
<style>

/* Main application */
.stApp {
    background: linear-gradient(135deg, #071525 0%, #102b43 100%);
    color: #f1f5f9;
}

/* Main container */
.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0b1e30;
    border-right: 1px solid #24445d;
}

section[data-testid="stSidebar"] * {
    color: #e2f3f8;
}

/* Hero banner */
.hero {
    background: linear-gradient(120deg, #123c58, #087e8b);
    padding: 32px;
    border-radius: 18px;
    margin-bottom: 24px;
    border: 1px solid #2c8792;
    box-shadow: 0 10px 30px rgba(0,0,0,0.22);
}

.hero h1 {
    color: #ffffff !important;
    font-size: 2.5rem;
    font-weight: 800;
    margin-bottom: 8px;
}

.hero p {
    color: #d4f5f5 !important;
    font-size: 1.05rem;
}

/* Headings */
h1, h2, h3, h4 {
    color: #e5f7ff !important;
}

/* General text */
p, label, .stMarkdown {
    color: #d4e4ef;
}

/* Cards */
.result-card {
    background: #142d43;
    border: 1px solid #28516b;
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 15px;
    box-shadow: 0 5px 18px rgba(0,0,0,0.12);
}

/* Notice */
.notice {
    background: #332b1c;
    color: #ffe5a3;
    border-left: 5px solid #e5a83b;
    padding: 17px;
    border-radius: 10px;
    margin-bottom: 22px;
    line-height: 1.6;
}

/* Text inputs */
.stTextInput input,
.stTextArea textarea {
    background: #142d43 !important;
    color: #ffffff !important;
    border: 1px solid #36718a !important;
    border-radius: 9px !important;
}

/* Select boxes */
.stSelectbox [data-baseweb="select"],
.stMultiSelect [data-baseweb="select"] {
    background: #142d43 !important;
    border-radius: 9px;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(90deg, #087e8b, #13a8a0);
    color: #ffffff !important;
    border: none;
    border-radius: 10px;
    padding: 0.7rem 1.2rem;
    font-weight: 700;
    transition: all 0.25s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: linear-gradient(90deg, #13a8a0, #21c5b5);
    color: white !important;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(19,168,160,0.25);
}

/* Radio buttons */
.stRadio label {
    color: #e2f3f8 !important;
}

/* Expanders */
div[data-testid="stExpander"] {
    background: #142d43;
    border: 1px solid #28516b;
    border-radius: 12px;
}

/* Alerts */
div[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Dividers */
hr {
    border-color: #28516b !important;
}

/* Captions */
.stCaption {
    color: #9bb4c5 !important;
}

/* Footer */
.footer {
    text-align: center;
    color: #91aabd;
    font-size: 0.9rem;
    padding: 15px;
}

/* Hide default menu */
#MainMenu {
    visibility: hidden;
}

/* Smooth page appearance */
.stApp {
    animation: fadeIn 0.5s ease-in-out;
}

@keyframes fadeIn {
    from {opacity: 0.75;}
    to {opacity: 1;}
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
    "last_result": None
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# SUPABASE CONNECTION
# ==========================================

supabase = get_supabase()

if supabase is None:
    st.error(
        "Supabase connection unavailable. "
        "Please check Streamlit Cloud Secrets."
    )
    st.stop()


# ==========================================
# SESSION RESTORE
# ==========================================

if (
    st.session_state.access_token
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

    try:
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
    <p>
        Intelligent-looking rule-based symptom guidance
        · Student Capstone Project
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="notice">
    <b>EDUCATIONAL DEMONSTRATION ONLY</b><br>
    CareLens is not a medical device. It cannot diagnose,
    rule out, or treat disease. Its predefined rules provide
    general educational messages only. Never use its output
    to make healthcare decisions.
</div>
""", unsafe_allow_html=True)


# ==========================================
# LOGIN / SIGNUP
# ==========================================

if not st.session_state.user_id:

    st.markdown("## 🔐 Welcome to CareLens")

    st.markdown(
        '<div class="result-card">'
        '<h3>Secure Account Access</h3>'
        '<p>Sign in or create an account to access your dashboard.</p>'
        '</div>',
        unsafe_allow_html=True
    )

    auth_mode = st.radio(
        "Choose account option",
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
            "Continue →",
            use_container_width=True,
            type="primary"
        )

    if submit:

        if not email.strip() or not password:

            st.warning("Please enter your email and password.")

        else:

            try:

                if auth_mode == "Login":

                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if store_login_session(response):
                        st.success("Welcome back! Login successful.")
                        st.rerun()

                    else:
                        st.error(
                            "Login did not return an authenticated session. "
                            "Check your account and email confirmation."
                        )

                else:

                    response = supabase.auth.sign_up({
                        "email": email.strip(),
                        "password": password
                    })

                    if store_login_session(response):

                        st.success("Account created successfully!")
                        st.rerun()

                    else:

                        st.info(
                            "Account creation submitted. "
                            "If email confirmation is enabled, verify "
                            "your email and then log in."
                        )

            except Exception as e:

                st.error(f"Authentication failed: {e}")

    st.stop()


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.markdown(
    "<h2 style='color:#20c5bd;'>🩺 CareLens</h2>",
    unsafe_allow_html=True
)

st.sidebar.markdown("---")

st.sidebar.success("Account Connected")

st.sidebar.markdown(
    f"**Logged in as**  \n{st.session_state.user_email}"
)

st.sidebar.markdown("---")

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Symptom Checker",
        "Assessment History",
        "About Project"
    ]
)

st.sidebar.markdown("---")

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):
    logout()

st.sidebar.caption(
    "CareLens v1.0 · Educational Demo"
)


# ==========================================
# SYMPTOM CHECKER
# ==========================================

if page == "Symptom Checker":

    st.title("🩺 Symptom Checker")

    st.caption(
        "Select your current symptoms for general educational messages."
    )

    st.markdown("### 01 · Select Symptoms")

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
        format_func=lambda x: x.replace("_", " ").title(),
        placeholder="Search and select symptoms..."
    )

    if selected:

        st.markdown(
            f"""
            <div class="result-card">
                <b>Selected inputs</b><br>
                {", ".join(x.replace("_", " ").title() for x in selected)}
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()

    # ======================================
    # EMERGENCY SCREENING
    # ======================================

    st.markdown("### 02 · Emergency Warning Screen")

    st.error(
        "If any of these warning signs are happening now, "
        "seek emergency medical help immediately. "
        "Do not wait for an application result."
    )

    selected_emergency_keys = st.multiselect(
        "Select any warning signs happening now",
        options=list(RED_FLAGS.keys()),
        format_func=lambda x: RED_FLAGS[x],
        placeholder="Select warning signs if applicable..."
    )

    flags = emergency_flags(selected_emergency_keys)

    st.divider()

    # ======================================
    # ANALYSIS
    # ======================================

    st.markdown("### 03 · Assessment")

    if st.button(
        "🔍 Analyze Selected Symptoms",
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

            st.success("Rule-based educational assessment completed!")

    # ======================================
    # OUTPUT DISPLAY
    # ======================================

    result = st.session_state.last_result

    if result:

        st.divider()

        st.markdown("### 04 · Assessment Output")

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
                "They are not ML predictions, diagnoses, or "
                "disease probabilities."
            )

            for suggestion in result["suggestions"]:

                st.markdown(
                    f"""
                    <div class="result-card">
                        <span style="color:#20c5bd;">●</span>
                        {suggestion}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        readable_symptoms = [
            str(x).replace("_", " ").title()
            for x in result["symptoms"]
        ]

        st.markdown(
            "**Selected symptom inputs:** "
            + (
                ", ".join(readable_symptoms)
                if readable_symptoms
                else "None"
            )
        )

        st.warning(
            "This application is not clinically validated. "
            "Discuss persistent, worsening, or concerning symptoms "
            "with a qualified healthcare professional."
        )

        # ==================================
        # PDF DOWNLOAD
        # ==================================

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

    st.caption(
        "View your previously saved assessments."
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

                created_at = record.get(
                    "created_at",
                    "Date unavailable"
                )

                with st.expander(
                    f"📄 Assessment {index} · {created_at}",
                    expanded=(index == 1)
                ):

                    symptoms = record.get("symptoms") or []
                    suggestions = record.get("suggestions") or []
                    flags = record.get("emergency_flags") or []

                    st.markdown("#### Selected Symptoms")

                    if symptoms:

                        for symptom in symptoms:
                            st.write(
                                "• "
                                + str(symptom).replace("_", " ").title()
                            )

                    else:

                        st.write("No symptoms recorded.")

                    st.markdown("#### Educational Guidance")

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

                    st.markdown("#### Emergency Warning Signs")

                    if flags:

                        for flag in flags:
                            st.write(f"⚠️ {flag}")

                    else:

                        st.write("None selected.")


# ==========================================
# ABOUT PROJECT
# ==========================================

elif page == "About Project":

    st.title("ℹ️ About CareLens")

    st.markdown("""
    <div class="result-card">
        <h3 style="color:#20c5bd;">Project Overview</h3>
        CareLens is a student capstone educational software
        demonstration that illustrates a simple rule-based
        symptom guidance workflow.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🛠 Technologies Used")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("""
        <div class="result-card">
            <h4>Frontend & Backend</h4>
            Python<br>
            Streamlit<br>
            ReportLab
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("""
        <div class="result-card">
            <h4>Database & Authentication</h4>
            Supabase Authentication<br>
            PostgreSQL<br>
            Row Level Security
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### ✨ Main Features")

    features = [
        "Secure user registration and login",
        "Symptom selection interface",
        "Emergency warning-sign screening",
        "Predefined rule-based educational messages",
        "Assessment storage in Supabase",
        "Personal assessment history",
        "PDF report generation"
    ]

    for feature in features:
        st.markdown(f"- {feature}")

    st.markdown("### ⚠️ System Limitations")

    st.warning(
        "CareLens does not use a trained ML model. It does not "
        "diagnose, predict diseases, estimate disease probabilities, "
        "or recommend treatment. It is not clinically validated "
        "and must not be used to make healthcare decisions."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown("""
<div class="footer">
    © 2026 CareLens | Student Capstone Project<br>
    Educational Demonstration Only
</div>
""", unsafe_allow_html=True)
