
import os
import streamlit as st
from supabase import create_client


def get_supabase():
    """Create Supabase client using Streamlit secrets or environment variables."""
    try:
        url = os.getenv("SUPABASE_URL", "").strip()
        key = (
            os.getenv("SUPABASE_PUBLISHABLE_KEY", "").strip()
            or os.getenv("SUPABASE_ANON_KEY", "").strip()
        )

        if not url:
            url = str(st.secrets.get("SUPABASE_URL", "")).strip()

        if not key:
            key = (
                str(st.secrets.get("SUPABASE_PUBLISHABLE_KEY", "")).strip()
                or str(st.secrets.get("SUPABASE_ANON_KEY", "")).strip()
            )

        if not url or not key:
            st.error("Supabase URL or publishable key is missing.")
            return None

        return create_client(url, key)

    except Exception as e:
        st.error(f"Supabase connection error: {e}")
        return None


def restore_session(client, access_token, refresh_token):
    """Restore an existing authenticated session."""
    if client is None or not access_token or not refresh_token:
        return None

    try:
        client.auth.set_session(access_token, refresh_token)
        return client.auth.get_session()
    except Exception:
        return None


def save_assessment(client, user_id, symptoms, suggestions, flagged):
    """Save an assessment for the currently authenticated user."""
    if client is None:
        raise RuntimeError("Supabase client is not connected.")

    if not user_id:
        raise RuntimeError("Please log in before saving.")

    session = client.auth.get_session()

    if not session or not session.user:
        raise RuntimeError("Your login session has expired. Please log in again.")

    if str(session.user.id) != str(user_id):
        raise RuntimeError("User ID does not match the authenticated session.")

    payload = {
        "user_id": str(user_id),
        "symptoms": symptoms or [],
        "suggestions": suggestions or [],
        "emergency_flags": flagged or []
    }

    response = client.table("assessments").insert(payload).execute()

    if not response.data:
        raise RuntimeError("Supabase did not confirm the assessment insert.")

    return response.data


def get_history(client, user_id):
    """Retrieve assessments belonging only to the logged-in user."""
    if client is None:
        raise RuntimeError("Supabase client is not connected.")

    if not user_id:
        raise RuntimeError("Please log in to view history.")

    session = client.auth.get_session()

    if not session or not session.user:
        raise RuntimeError("Your login session has expired.")

    if str(session.user.id) != str(user_id):
        raise RuntimeError("User ID does not match the authenticated session.")

    response = (
        client.table("assessments")
        .select("id, created_at, symptoms, suggestions, emergency_flags")
        .eq("user_id", str(user_id))
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )

    return response.data or []
