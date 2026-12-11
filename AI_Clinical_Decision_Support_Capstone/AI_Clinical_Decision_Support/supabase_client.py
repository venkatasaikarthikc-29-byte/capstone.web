import os
import streamlit as st
from supabase import create_client

def get_supabase():
    url = os.getenv("SUPABASE_URL") or st.secrets.get("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_ANON_KEY") or st.secrets.get("SUPABASE_ANON_KEY", "")
    if not url or not key or "YOUR_" in url or "YOUR_" in key:
        return None
    return create_client(url, key)

def save_assessment(client, user_id, symptoms, suggestions, flagged):
    payload = {
        "user_id": user_id,
        "symptoms": symptoms,
        "suggestions": suggestions,
        "emergency_flags": flagged
    }
    return client.table("assessments").insert(payload).execute()

def get_history(client, user_id):
    return (client.table("assessments")
            .select("id,created_at,symptoms,suggestions,emergency_flags")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(50).execute().data)
