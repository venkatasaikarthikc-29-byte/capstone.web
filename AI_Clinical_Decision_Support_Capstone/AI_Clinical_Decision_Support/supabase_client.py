
import os
import streamlit as st
from supabase import create_client


def get_supabase():
    """Connect using environment variables or Streamlit Cloud Secrets."""

    try:
        url = os.getenv("SUPABASE_URL", "").strip()
        key = (
            os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip()
            or os.getenv("SUPABASE_ANON_KEY", "").strip()
        )

        # Read Streamlit Cloud Secrets if environment variables are absent.
        try:
            if not url:
                url = str(st.secrets.get("SUPABASE_URL", "")).strip()

            if not key:
                key = (
                    str(st.secrets.get("SUPABASE_PUBLISHABLE_KEY", "")).strip()
                    or str(st.secrets.get("SUPABASE_ANON_KEY", "")).strip()
                )
        except Exception:
            pass

        if not url or not key:
            return None

        if "YOUR_" in url or "YOUR_" in key:
            return None

        return create_client(url, key)

    except Exception as e:
        st.error(f"Supabase connection error: {e}")
        return None


def restore_session(client, access_token, refresh_token):
    """Restore the authenticated Supabase session."""

    if client is None or not access_token or not refresh_token:
        return False

    try:
        client.auth.set_session(access_token, refresh_token)
        session = client.auth.get_session()

        if session:
            return session

        return False

    except Exception:
        return False


def save_assessment(client, user_id, symptoms, suggestions, flagged):
    """Insert an assessment belonging to the authenticated user."""

    if client is None:
        raise RuntimeError("Supabase client is not connected.")

    if not user_id:
        raise RuntimeError("Please log in before saving an assessment.")

    payload = {
        "user_id": str(user_id),
        "symptoms": symptoms or [],
        "suggestions": suggestions or [],
        "emergency_flags": flagged or []
    }

    response = (
        client
        .table("assessments")
        .insert(payload)
        .execute()
    )

    return response


def get_history(client, user_id):
    """Get the latest 50 assessments for the logged-in user."""

    if client is None:
        raise RuntimeError("Supabase client is not connected.")

    if not user_id:
        raise RuntimeError("Please log in to view assessment history.")

    response = (
        client
        .table("assessments")
        .select(
            "id, created_at, symptoms, suggestions, emergency_flags"
        )
        .eq("user_id", str(user_id))
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )

    return response.data or []


def test_connection():
    """Test access to the assessments table."""

    client = get_supabase()

    if client is None:
        st.error(
            "Supabase is not configured. "
            "Please check your Streamlit Cloud Secrets."
        )
        return False

    try:
        client.table("assessments").select("id").limit(1).execute()
        st.success("Supabase database connection successful!")
        return True

    except Exception as e:
        st.error(f"Supabase database test failed: {e}")
        return False
