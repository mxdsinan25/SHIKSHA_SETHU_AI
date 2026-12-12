"""Smart AI Tutor & Regional Language Learning UI."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.database import log_topic_studied
from src.gemini_client import (
    DIFFICULTY_LEVELS,
    SUPPORTED_LANGUAGES,
    GeminiClient,
)
from src.views import render_study_material_panel


def render_tutor_view(client: GeminiClient | None, user_id: int = 1) -> None:
    """Render the Smart AI Tutor and regional-language follow-up Q&A view."""
    st.subheader("Smart AI Tutor")
    st.caption(
        "Upload your PDF, Word, PowerPoint, or text notes—or enter any topic—and learn "
        "in your preferred language at your own pace."
    )

    notes_text, note_name = render_study_material_panel("tutor", client=client, user_id=user_id)

    col_topic, col_diff, col_lang = st.columns([2, 1, 1])
    with col_topic:
        topic_placeholder = (
            f"Optional: specific topic inside '{note_name}' (or leave blank to explain the whole file)"
            if note_name
            else "Enter a topic (e.g., Operating Systems Deadlocks, Cell Mitosis, GST)..."
        )
        topic = st.text_input(
            "Topic or Focus Question",
            value=st.session_state.get("active_topic", ""),
            placeholder=topic_placeholder,
            key="tutor_topic_field",
        )
    with col_diff:
        difficulty = st.selectbox(
            "Difficulty Level",
            options=DIFFICULTY_LEVELS,
            index=DIFFICULTY_LEVELS.index(st.session_state.get("preferred_difficulty", "Beginner")),
            key="tutor_difficulty_field",
        )
    with col_lang:
        language = st.selectbox(
            "Preferred Language",
            options=SUPPORTED_LANGUAGES,
            index=SUPPORTED_LANGUAGES.index(st.session_state.get("preferred_language", "English")),
            key="tutor_language_field",
        )

    st.session_state.preferred_difficulty = difficulty
    st.session_state.preferred_language = language
    st.session_state.active_topic = topic.strip()

    action_col1, action_col2 = st.columns([2, 1])
    btn_label = (
        f"Explain Notes in {language}"
        if notes_text and not topic.strip()
        else f"Explain in {language}"
    )
    explain_clicked = action_col1.button(
        btn_label,
        type="primary",
        use_container_width=True,
        disabled=client is None,
    )
    if action_col2.button("Clear Explanation", use_container_width=True):
        st.session_state.tutor_explanation = ""
        st.session_state.tutor_chat = []
        st.rerun()

    if explain_clicked:
        effective_topic = topic.strip() or (Path(note_name).stem if note_name else "")
        if not effective_topic and not notes_text:
            st.warning("Please upload study notes or enter a topic first.")
        elif client is not None:
            with st.spinner(f"Preparing your {difficulty.lower()} explanation in {language}..."):
                try:
                    explanation, model_used = client.generate_explanation(
                        topic=effective_topic,
                        difficulty=difficulty,
                        language=language,
                        notes_text=notes_text,
                    )
                    st.session_state.tutor_explanation = explanation
                    st.session_state.tutor_model_used = model_used
                    st.session_state.tutor_topic_explained = effective_topic
                    st.session_state.tutor_language_explained = language
                    st.session_state.tutor_chat = []
                    log_topic_studied(
                        topic=effective_topic,
                        difficulty=difficulty,
                        language=language,
                        summary_notes=explanation,
                        user_id=user_id,
                    )
                    st.toast("Explanation ready!", icon="💡")
                except RuntimeError as err:
                    st.error(str(err))

    explanation_text = st.session_state.get("tutor_explanation", "")
    if not explanation_text:
        st.info(
            "Upload your study material above or enter a topic, then click **Explain** to begin."
        )
        return

    exp_tab, qa_tab = st.tabs(["Explanation & Analogies", "Follow-Up Q&A Chat"])

    with exp_tab:
        st.markdown(explanation_text)
        st.divider()
        cta_col1, cta_col2 = st.columns([2, 1])
        studied_label = st.session_state.get("tutor_topic_explained", topic)
        cta_col1.caption(
            f"Studied: **{studied_label}** in **{st.session_state.get('tutor_language_explained', language)}**"
        )
        if cta_col2.button("Practice Quiz on This Material →", type="primary", use_container_width=True):
            st.session_state.active_topic = studied_label
            st.session_state.nav_page = "AI Quiz & Evaluation"
            st.session_state.quiz_data = None
            st.session_state.quiz_results = None
            st.rerun()

    with qa_tab:
        chat_history: list[dict[str, str]] = st.session_state.get("tutor_chat", [])
        if not chat_history:
            st.info(
                f"Ask any doubt about **{st.session_state.get('tutor_topic_explained', 'your notes')}** "
                f"and receive an answer in **{language}**."
            )
        for msg in chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        with st.form("tutor_followup_form", clear_on_submit=True):
            q_col, btn_col = st.columns([4, 1])
            followup_q = q_col.text_input(
                "Ask a follow-up question",
                placeholder=f"Ask a doubt in {language} or English...",
                label_visibility="collapsed",
            )
            ask_submitted = btn_col.form_submit_button("Ask", type="primary", use_container_width=True)

        if ask_submitted:
            if not followup_q.strip():
                st.warning("Type a question first.")
            elif client is not None:
                chat_history.append({"role": "user", "content": followup_q.strip()})
                with st.spinner(f"Answering in {language}..."):
                    try:
                        reply, _ = client.answer_followup(
                            topic=st.session_state.get("tutor_topic_explained", topic),
                            difficulty=difficulty,
                            language=language,
                            explanation_context=explanation_text,
                            chat_history=chat_history,
                            user_question=followup_q.strip(),
                            notes_text=notes_text,
                        )
                        chat_history.append({"role": "assistant", "content": reply})
                        st.session_state.tutor_chat = chat_history
                        st.rerun()
                    except RuntimeError as err:
                        st.error(str(err))
