"""Shiksha Setu AI 2.0 — Main Streamlit Entry Point."""

from __future__ import annotations

import streamlit as st

from src.database import get_dashboard_summary, init_db
from src.gemini_client import DEFAULT_MODEL, GeminiClient, GeminiConfigError, has_valid_api_key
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

HERO_CSS = """
<style>
    .shiksha-banner {
        background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
        color: #FFFFFF;
        padding: 1.1rem 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    .shiksha-banner h1 {
        margin: 0;
        font-size: 1.8rem;
        color: #FFFFFF;
    }
    .shiksha-banner p {
        margin: 0.25rem 0 0 0;
        opacity: 0.92;
        font-size: 0.98rem;
    }
</style>
"""


def _init_session_state() -> None:
    """Initialize shared Streamlit session state keys."""
    defaults = {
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
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


@st.cache_resource
def _load_gemini_client() -> GeminiClient:
    """Create and cache GeminiClient using .env configuration."""
    return GeminiClient(default_model=DEFAULT_MODEL)


def main() -> None:
    """Run the Shiksha Setu AI 2.0 Streamlit application."""
    init_db()
    _init_session_state()
    st.markdown(HERO_CSS, unsafe_allow_html=True)

    st.markdown(
        """
        <div class="shiksha-banner">
            <h1>🎓 Shiksha Setu AI 2.0</h1>
            <p>Learn in Your Language. Understand Your Way.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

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

    with st.sidebar:
        st.title("Workspace")
        selected_page = st.radio(
            "Navigate",
            options=PAGES,
            index=PAGES.index(st.session_state.nav_page),
            label_visibility="collapsed",
        )
        st.session_state.nav_page = selected_page

        if st.session_state.get("active_note_name"):
            st.info(f"Active Notes: **{st.session_state.active_note_name}**")

        st.divider()
        summary = get_dashboard_summary()
        st.caption("Your Study Summary")
        s1, s2 = st.columns(2)
        s1.metric("Notes", summary["notes_uploaded"])
        s2.metric("Avg Score", f"{summary['average_score']}%")

        st.divider()
        if client is not None:
            st.success("AI Tutor Connected")
        else:
            st.error("API Key Missing (.env)")

    if selected_page == "Smart AI Tutor":
        render_tutor_view(client)
    elif selected_page == "AI Quiz & Evaluation":
        render_quiz_view(client)
    else:
        render_dashboard_view()


if __name__ == "__main__":
    main()
