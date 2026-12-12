"""Learning Progress Dashboard UI backed by SQLite and Pandas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.database import (
    delete_quiz_attempt,
    delete_topic_studied,
    delete_uploaded_note,
    get_dashboard_summary,
    get_note_by_id,
    get_quiz_attempts,
    get_topics_studied,
    get_uploaded_notes,
    reset_all_progress,
)


from src.styles import DEFAULT_THEME


def render_dashboard_view(user_id: int = 1) -> None:
    """Render metrics, performance charts, weak topics, and study materials."""
    st.subheader("Learning Progress Dashboard")
    st.caption("Track your uploaded study notes, studied topics, quiz scores, and weak areas.")

    summary = get_dashboard_summary(user_id=user_id)
    theme_cfg = st.session_state.get("user_theme", DEFAULT_THEME)
    chart_color = theme_cfg.get("primary_color", DEFAULT_THEME["primary_color"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Topics Learned", summary["total_topics_learned"])
    m2.metric("Uploaded Notes", summary["notes_uploaded"])
    m3.metric("Quizzes Taken", summary["quizzes_taken"])
    m4.metric("Average Score", f"{summary['average_score']}%")

    perf_tab, notes_tab, topics_tab = st.tabs(
        ["Quiz Performance & Weak Topics", "My Uploaded Notes", "Topics Studied History"]
    )

    with perf_tab:
        quizzes_df = get_quiz_attempts(user_id=user_id)
        if quizzes_df.empty:
            st.info("Take a quiz in **AI Quiz & Evaluation** to see your progress here.")
        else:
            chart_col, weak_col = st.columns([3, 2])

            with chart_col:
                st.markdown("#### Recent Quiz Performance (%)")
                ordered = quizzes_df.sort_values("id").tail(12).copy()
                ordered["label"] = ordered.apply(
                    lambda row: f"#{row['id']} {row['topic'][:18]}", axis=1
                )
                chart_df = ordered.set_index("label")[["percentage"]]
                st.bar_chart(chart_df, color=chart_color)

            with weak_col:
                st.markdown("#### Weak Topics to Review (< 80%)")
                weak_df: pd.DataFrame = summary["weak_topics_df"]  # type: ignore[assignment]
                if weak_df.empty:
                    st.success("No weak topics right now—you're scoring 80%+ across topics!")
                else:
                    st.dataframe(
                        weak_df.rename(
                            columns={
                                "topic": "Topic",
                                "language": "Language",
                                "attempts": "Attempts",
                                "avg_pct": "Avg %",
                                "latest_pct": "Latest %",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                    top_weak = str(weak_df.iloc[0]["topic"])
                    top_lang = str(weak_df.iloc[0]["language"])
                    if st.button(
                        f"Review '{top_weak}' in Tutor →",
                        type="primary",
                        use_container_width=True,
                    ):
                        st.session_state.active_topic = top_weak
                        st.session_state.preferred_language = top_lang
                        st.session_state.nav_page = "Smart AI Tutor"
                        st.rerun()

            st.markdown("#### Recent Quiz Attempts")
            display_quiz_df = quizzes_df[
                ["id", "topic", "difficulty", "language", "score", "total_questions", "percentage", "attempted_at"]
            ].copy()
            display_quiz_df["weak_concepts"] = quizzes_df["weak_concepts"].apply(
                lambda items: ", ".join(items) if items else "None"
            )
            st.dataframe(display_quiz_df, use_container_width=True, hide_index=True)

            del_col1, del_col2 = st.columns([1, 3])
            selected_quiz_id = del_col1.number_input(
                "Attempt ID to delete",
                min_value=1,
                step=1,
                key="delete_quiz_id",
            )
            if del_col2.button("Delete Quiz Attempt"):
                if delete_quiz_attempt(int(selected_quiz_id), user_id=user_id):
                    st.toast("Quiz attempt deleted.", icon="🗑️")
                    st.success(f"Deleted quiz attempt #{int(selected_quiz_id)}.")
                    st.rerun()
                else:
                    st.warning("Quiz attempt ID not found.")

    with notes_tab:
        notes_df = get_uploaded_notes(user_id=user_id)
        if notes_df.empty:
            st.info(
                "No study notes uploaded yet. Upload a PDF, Word, Text, or PowerPoint file "
                "inside **Smart AI Tutor** or **AI Quiz & Evaluation**."
            )
        else:
            st.dataframe(
                notes_df[["id", "filename", "file_type", "unit_count", "unit_label", "char_count", "uploaded_at"]],
                use_container_width=True,
                hide_index=True,
            )

            n_col1, n_col2, n_col3, n_col4 = st.columns([1, 2, 2, 2])
            selected_note_id = n_col1.number_input(
                "Note ID",
                min_value=1,
                step=1,
                key="dashboard_note_id",
            )
            if n_col2.button("Open in Tutor", use_container_width=True):
                note = get_note_by_id(int(selected_note_id), user_id=user_id)
                if note is not None:
                    st.session_state.active_note_id = int(note["id"])
                    st.session_state.active_note_name = str(note["filename"])
                    st.session_state.active_notes_text = str(note["content"])
                    st.session_state.active_topic = ""
                    st.session_state.nav_page = "Smart AI Tutor"
                    st.toast(f"Opened {note['filename']} in Tutor", icon="📖")
                    st.rerun()
                else:
                    st.warning("Note ID not found.")

            if n_col3.button("Quiz on This Note", use_container_width=True):
                note = get_note_by_id(int(selected_note_id), user_id=user_id)
                if note is not None:
                    st.session_state.active_note_id = int(note["id"])
                    st.session_state.active_note_name = str(note["filename"])
                    st.session_state.active_notes_text = str(note["content"])
                    st.session_state.active_topic = ""
                    st.session_state.nav_page = "AI Quiz & Evaluation"
                    st.toast(f"Loaded {note['filename']} for Quiz", icon="📝")
                    st.rerun()
                else:
                    st.warning("Note ID not found.")

            if n_col4.button("Delete Note", use_container_width=True):
                if delete_uploaded_note(int(selected_note_id), user_id=user_id):
                    if st.session_state.get("active_note_id") == int(selected_note_id):
                        st.session_state.active_note_id = 0
                        st.session_state.active_note_name = ""
                        st.session_state.active_notes_text = ""
                    st.toast("Study note deleted.", icon="🗑️")
                    st.success(f"Deleted note #{int(selected_note_id)}.")
                    st.rerun()
                else:
                    st.warning("Note ID not found.")

    with topics_tab:
        topics_df = get_topics_studied(user_id=user_id)
        if topics_df.empty:
            st.info("No topics studied yet. Start in **Smart AI Tutor**!")
        else:
            st.dataframe(
                topics_df[["id", "topic", "difficulty", "language", "studied_at"]],
                use_container_width=True,
                hide_index=True,
            )

            t_col1, t_col2, t_col3 = st.columns([1, 2, 2])
            topic_id_del = t_col1.number_input(
                "Topic ID to delete",
                min_value=1,
                step=1,
                key="delete_topic_id",
            )
            if t_col2.button("Delete Topic Log"):
                if delete_topic_studied(int(topic_id_del), user_id=user_id):
                    st.toast("Topic log deleted.", icon="🗑️")
                    st.success(f"Deleted topic log #{int(topic_id_del)}.")
                    st.rerun()
                else:
                    st.warning("Topic log ID not found.")
            if t_col3.button("Reset All Progress"):
                reset_all_progress(user_id=user_id)
                st.session_state.active_note_id = 0
                st.session_state.active_note_name = ""
                st.session_state.active_notes_text = ""
                st.toast("Progress reset.", icon="🔄")
                st.success("All study history and notes cleared.")
                st.rerun()
