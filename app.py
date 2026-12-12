"""Shiksha Setu AI 2.0 — Main Streamlit Entry Point."""

from __future__ import annotations

import html

import streamlit as st

from src.database import get_dashboard_summary, get_user_theme, init_db
from src.gemini_client import DEFAULT_MODEL, GeminiClient, GeminiConfigError, has_valid_api_key
from src.styles import DEFAULT_THEME, inject_aesthetic_theme
from src.views import render_color_customizer, sync_theme_state
from src.views.auth import render_auth_view
from src.views.dashboard import render_dashboard_view
from src.views.quiz import render_quiz_view
from src.views.tutor import render_tutor_view

PAGES = [
    "Smart AI Tutor",
    "AI Quiz & Evaluation",
    "Progress Dashboard",
]

st.set_page_config(
    page_title="Shiksha Setu AI 2.0",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _init_session_state() -> None:
    """Initialize shared Streamlit session state keys."""
    defaults = {
        "current_user": None,
        "user_theme": DEFAULT_THEME.copy(),
        "theme_loaded_for_user": None,
        "recovery_identifier": "",
        "recovery_question": "",
        "nav_page": "Smart AI Tutor",
        "active_topic": "",
        "active_note_id": 0,
        "active_note_name": "",
        "active_notes_text": "",
        "last_uploaded_sig": "",
        "preferred_language": "English",
        "preferred_difficulty": "Beginner",
        "preferred_num_questions": 5,
        "tutor_explanation": "",
        "tutor_chat": [],
        "quiz_data": None,
        "quiz_results": None,
        "quiz_generation_id": 0,
        "quiz_attempt_id": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


@st.cache_resource
def _load_gemini_client() -> GeminiClient:
    """Create and cache GeminiClient using .env configuration."""
    return GeminiClient(default_model=DEFAULT_MODEL)


def _sign_out() -> None:
    """Clear active user session cleanly."""
    st.session_state.current_user = None
    st.session_state.theme_loaded_for_user = None
    sync_theme_state(DEFAULT_THEME.copy())
    st.session_state.active_note_id = 0
    st.session_state.active_note_name = ""
    st.session_state.active_notes_text = ""
    st.session_state.last_uploaded_sig = ""
    st.session_state.tutor_explanation = ""
    st.session_state.tutor_chat = []
    st.session_state.quiz_data = None
    st.session_state.quiz_results = None
    st.toast("Signed out cleanly.", icon="👋")


def main() -> None:
    """Run the Shiksha Setu AI 2.0 Streamlit application."""
    init_db()
    _init_session_state()

    current_user = st.session_state.get("current_user")
    user_id = int(current_user["id"]) if current_user is not None else None
    if user_id is not None and st.session_state.get("theme_loaded_for_user") != user_id:
        saved_theme = get_user_theme(user_id)
        if saved_theme is not None:
            sync_theme_state(saved_theme)
        st.session_state.theme_loaded_for_user = user_id

    inject_aesthetic_theme(st.session_state.get("user_theme"))

    header_left, header_right = st.columns([4.6, 1.4], vertical_alignment="top")
    with header_left:
        st.markdown(
            """
            <div class="shiksha-banner">
                <h1>🎓 Shiksha Setu AI 2.0</h1>
                <p>Learn in Your Language. Understand Your Way.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with header_right:
        render_color_customizer(user_id=user_id)

    client: GeminiClient | None = None
    if has_valid_api_key():
        try:
            client = _load_gemini_client()
        except GeminiConfigError as exc:
            st.warning(str(exc))
    else:
        st.warning(
            "**Gemini API key not configured.** Create a `.env` file in the project root "
            "(copy `.env.example`) and add `GEMINI_API_KEY=your_api_key_here`, then refresh."
        )

    if current_user is None:
        render_auth_view()
        return

    assert user_id is not None

    with st.sidebar:
        st.markdown(f"### 👋 {current_user['full_name']}")
        st.caption(f"Signed in as `@{current_user['username']}`")
        if st.button("Sign Out", use_container_width=True):
            _sign_out()
            st.rerun()

        st.divider()
        st.markdown("**Workspace**")
        selected_page = st.radio(
            "Navigate",
            options=PAGES,
            index=PAGES.index(st.session_state.nav_page),
            label_visibility="collapsed",
        )
        if selected_page != st.session_state.nav_page:
            st.session_state.nav_page = selected_page
            st.toast(f"Opened {selected_page}", icon="✨")

        active_note = st.session_state.get("active_note_name", "")
        if active_note:
            safe_note = html.escape(str(active_note))
            st.markdown(
                f"<div class='sidebar-glass-pill'>📄 <strong>Active Notes:</strong><br>{safe_note}</div>",
                unsafe_allow_html=True,
            )

        st.divider()
        summary = get_dashboard_summary(user_id=user_id)
        st.caption("Your Study Summary")
        s1, s2 = st.columns(2)
        s1.metric("Notes", summary["notes_uploaded"])
        s2.metric("Avg Score", f"{summary['average_score']}%")

        st.divider()
        if client is not None:
            st.markdown(
                "<div class='sidebar-glass-pill'>🟢 <strong>AI Tutor Connected</strong></div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div class='sidebar-glass-pill'>⚠️ <strong>API Key Missing (.env)</strong></div>",
                unsafe_allow_html=True,
            )

    if selected_page == "Smart AI Tutor":
        render_tutor_view(client, user_id=user_id)
    elif selected_page == "AI Quiz & Evaluation":
        render_quiz_view(client, user_id=user_id)
    else:
        render_dashboard_view(user_id=user_id)


if __name__ == "__main__":
    main()
