
import streamlit as st
from datetime import datetime

from supabase_client import get_supabase, restore_session, save_assessment, get_history
from safety import emergency_flags, RED_FLAGS
from rule_engine import generate_suggestions
from report import make_pdf


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CareLens | AI Clinical Support",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)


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
# CUSTOM DARK NAVY + TEAL THEME
# ==========================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #071525, #102b43);
    color: #f1f5f9;
}

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

section[data-testid="stSidebar"] {
    background: #0b1e30;
    border-right: 1px solid #1e4058;
}

section[data-testid="stSidebar"] * {
    color: #e2f3f8;
}

.hero {
    background: linear-gradient(120deg, #123c58, #087e8b);
    padding: 32px;
    border-radius: 18px;
    margin-bottom: 24px;
    border: 1px solid #2c8792;
    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
}

.hero h1 {
    color: white;
    font-size: 2.5rem;
    font-weight: 800;
}

.hero p {
    color: #d4f5f5;
    font-size: 1.05rem;
}

h1, h2, h3 {
    color: #e5f7ff !important;
}

p, label, .stMarkdown {
    color: #d4e4ef;
}

div[data-testid="stMetric"],
.result-card {
    background: #142d43;
    border: 1px solid #28516b;
    border-radius: 14px;
    padding: 18px;
}

.stTextInput input,
.stTextArea textarea {
    background: #142d43 !important;
    color: white !important;
    border: 1px solid #36718a !important;
    border-radius: 9px !important;
}

.stMultiSelect [data-baseweb="select"] {
    background: #142d43;
    border-radius: 9px;
}

.stMultiSelect span {
    color: #e5f7ff !important;
}

.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(90deg, #087e8b, #13a8a0);
    color: white !important;
    border: none;
    border-radius: 10px;
    padding: 0.65rem 1.2rem;
    font-weight: 700;
    transition: 0.25s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: linear-gradient(90deg, #13a8a0, #21c5b5);
    border: none;
    transform: translateY(-2px);
}

div[data-testid="stExpander"] {
    background: #142d43;
    border: 1px solid #28516b;
    border-radius: 12px;
}

div[data-testid="stAlert"] {
    border-radius: 10px;
}

hr {
    border-color: #28516b !important;
}

.small-muted {
    color: #9bb4c5;
    font-size: 0.9rem;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# COMMON HEADER
# ==========================================

def show_header():
    st.markdown("""
    <div class="hero">
        <h1>🩺 CareLens</h1>
        <p>
            An educational health information demonstration
            using rule-based guidance and secure assessment history.
        </p>
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# SUPABASE CONNECTION
# ==========================================

supabase = get_supabase()

if supabase is None:
    show_header()
    st.error("Unable to connect to Supabase.")
    st.info(
        "Check your Streamlit Cloud Secrets or local environment "
        "variables. Make sure SUPABASE_URL and "
        "SUPABASE_PUBLISHABLE_KEY are configured."
    )
    st.stop()


# ==========================================
# RESTORE LOGIN SESSION
# ==========================================

if (
    st.session_state.access_token
    and st.session_state.refresh_token
):
    try:
        restored = restore_session(
            supabase,
            st.session_state.access_token,
            st.session_state.refresh_token
        )

        if restored and getattr(restored, "user", None):
            st.session_state.user_id = str(restored.user.id)

    except Exception:
        st.session_state.user_id = None
        st.session_state.user_email = None
        st.session_state.access_token = None
        st.session_state.refresh_token = None


# ==========================================
# LOGIN / SIGNUP PAGE
# ==========================================

if not st.session_state.user_id:

    show_header()

    st.markdown("## Welcome to CareLens")
    st.write("Login or create an account to access the application.")

    login_tab, signup_tab = st.tabs(
        ["🔐 Login", "📝 Create Account"]
    )

    # --------------------------------------
    # LOGIN
    # --------------------------------------

    with login_tab:

        st.subheader("Login to your account")

        with st.form("login_form"):

            email = st.text_input(
                "Email Address",
                placeholder="Enter your email"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not email or not password:
                st.warning("Please enter both email and password.")

            else:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    session = response.session
                    user = response.user

                    if session and user:

                        st.session_state.user_id = str(user.id)
                        st.session_state.user_email = user.email
                        st.session_state.access_token = session.access_token
                        st.session_state.refresh_token = session.refresh_token

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error(
                            "Login was not completed. "
                            "Please check your credentials."
                        )

                except Exception as e:
                    st.error(f"Login failed: {e}")

    # --------------------------------------
    # SIGNUP
    # --------------------------------------

    with signup_tab:

        st.subheader("Create a new account")

        with st.form("signup_form"):

            new_email = st.text_input(
                "Email Address",
                placeholder="Enter your email"
            )

            new_password = st.text_input(
                "Create Password",
                type="password",
                placeholder="At least 6 characters"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if signup_button:

            if not new_email or not new_password or not confirm_password:
                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(new_password) < 6:
                st.warning("Password must contain at least 6 characters.")

            else:
                try:
                    response = supabase.auth.sign_up({
                        "email": new_email.strip(),
                        "password": new_password
                    })

                    if response.session and response.user:

                        st.session_state.user_id = str(response.user.id)
                        st.session_state.user_email = response.user.email
                        st.session_state.access_token = response.session.access_token
                        st.session_state.refresh_token = response.session.refresh_token

                        st.success("Account created successfully!")
                        st.rerun()

                    else:
                        st.success(
                            "Account created. Check your email to confirm "
                            "your account, then return here to log in."
                        )

                except Exception as e:
                    st.error(f"Account creation failed: {e}")

    st.markdown("---")

    st.caption(
        "CareLens is an educational demonstration, not a medical device "
        "or a substitute for professional medical advice."
    )

    st.stop()


# ==========================================
# LOGGED-IN DASHBOARD
# ==========================================

show_header()

with st.sidebar:

    st.markdown("## 🩺 CareLens")

    st.write("Welcome!")
    st.caption(st.session_state.user_email or "Logged-in user")

    st.markdown("---")

    page = st.radio(
        "Navigation",
        [
            "Symptom Checker",
            "Assessment History",
            "About Project"
        ]
    )

    st.markdown("---")

    if st.button("🚪 Logout", use_container_width=True):

        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        for key, value in DEFAULTS.items():
            st.session_state[key] = value

        st.rerun()


# ==========================================
# SYMPTOM CHECKER
# ==========================================

if page == "Symptom Checker":

    st.title("🔍 Symptom Checker")

    st.write(
        "Select the symptoms you want to record. "
        "CareLens provides general educational information only."
    )

    st.markdown("---")

    normal_symptoms = [
        "Fever",
        "Headache",
        "Cough",
        "Cold",
        "Runny Nose",
        "Sneezing",
        "Sore Throat",
        "Itchy Eyes",
        "Body Pain",
        "Fatigue",
        "Nausea",
        "Stomach Pain",
        "Dizziness",
        "Skin Rash"
    ]

    symptom_keys = {
        "Fever": "fever",
        "Headache": "headache",
        "Cough": "cough",
        "Cold": "cold",
        "Runny Nose": "runny_nose",
        "Sneezing": "sneezing",
        "Sore Throat": "sore_throat",
        "Itchy Eyes": "itchy_eyes",
        "Body Pain": "body_pain",
        "Fatigue": "fatigue",
        "Nausea": "nausea",
        "Stomach Pain": "stomach_pain",
        "Dizziness": "dizziness",
        "Skin Rash": "skin_rash"
    }

    st.subheader("1. Select symptoms")

    selected_labels = st.multiselect(
        "Choose the symptoms you are experiencing:",
        normal_symptoms,
        placeholder="Select one or more symptoms"
    )

    selected_symptoms = [
        symptom_keys[label]
        for label in selected_labels
    ]

    st.markdown("---")

    st.subheader("2. Emergency warning signs")

    st.warning(
        "If you are experiencing a possible emergency, "
        "seek urgent medical care. Do not delay care to use this application."
    )

    emergency_options = list(RED_FLAGS.keys())

    selected_emergency_keys = st.multiselect(
        "Select any warning signs that are actually present:",
        options=emergency_options,
        format_func=lambda key: RED_FLAGS[key],
        placeholder="Select warning signs if applicable"
    )

    st.markdown("---")

    if st.button(
        "Generate Assessment",
        type="primary",
        use_container_width=True
    ):

        if not selected_symptoms and not selected_emergency_keys:
            st.warning("Please select at least one item.")

        else:

            flags = emergency_flags(selected_emergency_keys)

            # Emergency safety gate:
            # Do not generate normal guidance when a warning sign is selected.
            if flags:
                suggestions = []

                st.session_state.last_result = {
                    "symptoms": selected_symptoms,
                    "suggestions": suggestions,
                    "flags": flags
                }

                st.error(
                    "Emergency warning sign selected. "
                    "CareLens will not generate normal guidance."
                )

                st.warning(
                    "Please contact local emergency services or seek "
                    "urgent medical care immediately if these symptoms "
                    "are occurring. Do not wait for an app assessment."
                )

            else:

                suggestions = generate_suggestions(selected_symptoms)

                st.session_state.last_result = {
                    "symptoms": selected_symptoms,
                    "suggestions": suggestions,
                    "flags": []
                }

                # Save normal assessment for logged-in user.
                if selected_symptoms:

                    try:
                        save_assessment(
                            supabase,
                            st.session_state.user_id,
                            selected_symptoms,
                            suggestions,
                            []
                        )

                        st.success(
                            "Assessment saved successfully to Supabase!"
                        )

                    except Exception as e:
                        st.error(
                            f"Could not save assessment: {e}"
                        )

    # --------------------------------------
    # DISPLAY LAST RESULT
    # --------------------------------------

    result = st.session_state.last_result

    if result:

        st.markdown("---")
        st.subheader("📋 Assessment Result")

        if result["flags"]:

            st.error("Emergency warning signs were selected.")

            for flag in result["flags"]:
                st.write(f"⚠️ {flag}")

            st.info(
                "Normal educational guidance was not generated "
                "because an emergency warning sign was selected."
            )

        else:

            st.success("Educational assessment generated.")

            st.markdown("### Selected Symptoms")

            if result["symptoms"]:
                for symptom in result["symptoms"]:
                    st.write(
                        f"• {symptom.replace('_', ' ').title()}"
                    )
            else:
                st.write("No symptoms selected.")

            st.markdown("### Rule-Based Educational Guidance")

            for suggestion in result["suggestions"]:
                st.info(suggestion)

        st.markdown("---")

        st.caption(
            "Important: These messages are general educational "
            "information. They do not identify the cause of symptoms, "
            "provide a diagnosis, or recommend treatment."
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
                label="📄 Download Assessment PDF",
                data=pdf_data,
                file_name="CareLens_Assessment_Report.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        except Exception as e:
            st.error(f"Could not generate PDF: {e}")


# ==========================================
# ASSESSMENT HISTORY
# ==========================================

elif page == "Assessment History":

    st.title("📚 Assessment History")

    st.write(
        "View the assessments saved to your account."
    )

    st.markdown("---")

    try:

        history = get_history(
            supabase,
            st.session_state.user_id
        )

        if history:

            st.success(
                f"{len(history)} saved assessment(s) found."
            )

            for index, item in enumerate(history, start=1):

                created_at = item.get("created_at", "Date unavailable")

                symptoms = item.get("symptoms") or []
                suggestions = item.get("suggestions") or []
                flags = item.get("emergency_flags") or []

                with st.expander(
                    f"Assessment {index} | {created_at}"
                ):

                    st.markdown("#### Selected Symptoms")

                    if symptoms:
                        for symptom in symptoms:
                            st.write(
                                f"• {str(symptom).replace('_', ' ').title()}"
                            )
                    else:
                        st.write("No symptoms recorded.")

                    st.markdown("#### Educational Guidance")

                    if suggestions:
                        for suggestion in suggestions:
                            st.info(str(suggestion))
                    else:
                        st.write("No normal guidance recorded.")

                    st.markdown("#### Emergency Warning Signs")

                    if flags:
                        for flag in flags:
                            st.error(f"⚠️ {flag}")
                    else:
                        st.write("No emergency warning signs recorded.")

        else:
            st.info("No saved assessments found.")

    except Exception as e:

        st.error(
            f"Could not load assessment history: {e}"
        )


# ==========================================
# ABOUT PROJECT
# ==========================================

elif page == "About Project":

    st.title("ℹ️ About CareLens")

    st.markdown("""
    ## CareLens – Educational Health Information Demonstration

    CareLens is a student capstone project designed to demonstrate
    a simple health-information workflow.

    ### Main Features

    - User registration and login
    - Symptom selection interface
    - Rule-based educational messages
    - Separate emergency warning checks
    - Supabase database integration
    - Individual assessment history
    - PDF assessment report generation

    ### Technologies Used

    | Technology | Purpose |
    |---|---|
    | Python | Application programming |
    | Streamlit | User interface |
    | Supabase | Authentication and database |
    | PostgreSQL | Assessment data storage |
    | ReportLab | PDF report generation |

    ### Application Workflow

    1. User creates an account or logs in.
    2. User selects symptoms.
    3. CareLens checks for selected emergency warning signs.
    4. Normal educational messages are generated only when no warning
       signs are selected.
    5. Eligible assessments are saved to Supabase.
    6. Users can view their history and download a PDF report.

    ### Important Disclaimer

    CareLens is an educational software demonstration.
    It is not a medical device, does not provide diagnoses,
    and must not be used to make medical decisions.

    If you may be experiencing a medical emergency,
    contact local emergency services or seek urgent medical care.
    """)


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center; color:#9bb4c5; padding:10px;">
        <p>🩺 <b>CareLens</b> | Student Capstone Project | 2026</p>
        <p>Educational demonstration only — not a medical device.</p>
    </div>
    """,
    unsafe_allow_html=True
)
