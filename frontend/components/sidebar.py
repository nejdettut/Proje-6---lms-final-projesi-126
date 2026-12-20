"""Session helpers and sidebar user status/logout component."""

from __future__ import annotations

from typing import Any

import streamlit as st

from frontend.services.api_client import APIError, LMSAPIClient


def get_api_client() -> LMSAPIClient:
    """Return an LMSAPIClient bound to the active session token."""
    token = st.session_state.get("access_token")
    return LMSAPIClient(token=token)


def get_current_user() -> dict[str, Any] | None:
    """Return the cached user dictionary from session state."""
    return st.session_state.get("user")


def clear_session() -> None:
    """Remove authentication and chat state from session_state."""
    for key in [
        "access_token",
        "user",
        "selected_course_id",
        "selected_lesson_id",
        "tutor_messages",
        "ai_generated_quiz",
    ]:
        st.session_state.pop(key, None)


def require_auth() -> dict[str, Any]:
    """Ensure the user is authenticated, otherwise stop rendering the page."""
    user = get_current_user()
    if not user or not st.session_state.get("access_token"):
        st.warning("Bu sayfayı görüntülemek için lütfen giriş yapın.")
        st.stop()
    return user


def render_sidebar_profile() -> None:
    """Render user identity badge and logout button in the sidebar."""
    user = get_current_user()
    if not user:
        return

    role_labels = {
        "admin": "Yönetici (Admin)",
        "instructor": "Eğitmen (Instructor)",
        "student": "Öğrenci (Student)",
    }
    role_text = role_labels.get(user.get("role", ""), user.get("role", ""))

    with st.sidebar:
        st.markdown("### AI-Powered LMS")
        st.markdown(f"**{user.get('full_name', '')}**")
        st.caption(f"{user.get('email', '')}")
        st.caption(f"Rol: `{role_text}`")
        st.divider()
        if st.button("Oturumu Kapat", use_container_width=True, key="sidebar_logout_btn"):
            try:
                get_api_client().logout()
            except APIError:
                pass
            clear_session()
            st.rerun()
