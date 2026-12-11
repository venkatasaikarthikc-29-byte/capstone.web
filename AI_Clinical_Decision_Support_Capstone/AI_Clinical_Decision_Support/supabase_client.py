
import os
import streamlit as st
from supabase import create_client


# ==========================================
# SUPABASE CONNECTION
# ==========================================

def get_supabase():

    try:
        # Read environment variables first
        url = os.getenv("SUPABASE_URL", "")

        key = (
            os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
            or os.getenv("SUPABASE_ANON_KEY", "")
        )

        # If environment variables are missing,
        # read Streamlit Cloud Secrets
        if not url or not key:
            try:
                url = url or st.secrets.get(
                    "SUPABASE_URL", ""
                )

                key = (
                    key
                    or st.secrets.get(
                        "SUPABASE_PUBLISHABLE_KEY", ""
                    )
                    or st.secrets.get(
                        "SUPABASE_ANON_KEY", ""
                    )
                )

            except Exception:
                return None

        # Check configuration
        if not url or not key:
            return None

        if "YOUR_" in url or "YOUR_" in key:
            return None

        # Create Supabase client
        client = create_client(url, key)

        return client

    except Exception as e:
        st.warning(f"Supabase connection error: {e}")
        return None


# ==========================================
# SAVE ASSESSMENT
# ==========================================

def save_assessment(
    client,
    user_id,
    symptoms,
    suggestions,
    flagged
):

    payload = {
        "user_id": user_id,
        "symptoms": symptoms,
        "suggestions": suggestions,
        "emergency_flags": flagged
    }

    response = (
        client
        .table("assessments")
        .insert(payload)
        .execute()
    )

    return response


# ==========================================
# GET ASSESSMENT HISTORY
# ==========================================

def get_history(client, user_id):

    response = (
        client
        .table("assessments")
        .select(
            "id, created_at, symptoms, "
            "suggestions, emergency_flags"
        )
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )

    return response.data


# ==========================================
# TEST CONNECTION
# ==========================================

def test_connection():

    client = get_supabase()

    if client is None:
        return False

    try:
        client.table("assessments").select("id").limit(1).execute()
        return True

    except Exception as e:
        st.error(f"Database test failed: {e}")
        return False
