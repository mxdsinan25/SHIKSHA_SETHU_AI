"""AI Quiz Generator & Smart Answer Evaluation UI."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.database import save_quiz_attempt
from src.gemini_client import (
    DIFFICULTY_LEVELS,
    SUPPORTED_LANGUAGES,
    GeminiClient,
    QuizResponse,
    WrongAnswerFeedback,
)
from src.views import render_study_material_panel


def _clear_quiz_attempt() -> None:
    """Clear selected quiz options and evaluation results so the user can re-attempt."""
    st.session_state.quiz_results = None
    st.session_state.quiz_attempt_id = int(st.session_state.get("quiz_attempt_id", 0)) + 1
    st.toast("Quiz options and results cleared! Ready to attempt again.", icon="🔄")


def render_quiz_view(client: GeminiClient | None, user_id: int = 1) -> None:
    """Render the customizable AI Quiz Generator and Smart Answer Evaluation view."""
    st.subheader("Practice Quiz & Smart Answer Evaluation")
    st.caption(
        "Choose how many questions you want, generate a quiz from your uploaded study notes "
        "or any topic, and get detailed coaching on every incorrect answer."
    )

    notes_text, note_name = render_study_material_panel("quiz", client=client, user_id=user_id)

    col_topic, col_diff, col_lang, col_count = st.columns([2, 1, 1, 1])
    with col_topic:
        topic_placeholder = (
            f"Optional: focus area inside '{note_name}' (or leave blank to quiz the whole file)"
            if note_name
            else "Enter a topic for your quiz..."
        )
        topic = st.text_input(
            "Quiz Topic",
            value=st.session_state.get("active_topic", ""),
            placeholder=topic_placeholder,
            key="quiz_topic_field",
        )
    with col_diff:
        difficulty = st.selectbox(
            "Difficulty Level",
            options=DIFFICULTY_LEVELS,
            index=DIFFICULTY_LEVELS.index(st.session_state.get("preferred_difficulty", "Beginner")),
            key="quiz_difficulty_field",
        )
    with col_lang:
        language = st.selectbox(
            "Quiz Language",
            options=SUPPORTED_LANGUAGES,
            index=SUPPORTED_LANGUAGES.index(st.session_state.get("preferred_language", "English")),
            key="quiz_language_field",
        )
    with col_count:
        num_questions = int(
            st.number_input(
                "No. of Questions",
                min_value=1,
                max_value=25,
                value=int(st.session_state.get("preferred_num_questions", 5)),
                step=1,
                key="quiz_num_questions_field",
                help="Enter how many questions you want in this quiz (1 to 25).",
            )
        )

    st.session_state.preferred_difficulty = difficulty
    st.session_state.preferred_language = language
    st.session_state.preferred_num_questions = num_questions
    st.session_state.active_topic = topic.strip()

    btn_label = (
        f"Generate {num_questions}-Question Quiz from Notes ({language})"
        if notes_text and not topic.strip()
        else f"Generate {num_questions}-Question Quiz in {language}"
    )

    if st.button(
        btn_label,
        type="primary",
        use_container_width=True,
        disabled=client is None,
    ):
        effective_topic = topic.strip() or (Path(note_name).stem if note_name else "")
        if not effective_topic and not notes_text:
            st.warning("Please upload study notes or enter a quiz topic first.")
        elif client is not None:
            with st.spinner(
                f"Creating {num_questions} question(s) on '{effective_topic}' in {language}..."
            ):
                try:
                    quiz, model_used = client.generate_quiz(
                        topic=effective_topic,
                        difficulty=difficulty,
                        language=language,
                        num_questions=num_questions,
                        notes_text=notes_text,
                    )
                    st.session_state.quiz_data = quiz
                    st.session_state.quiz_model_used = model_used
                    st.session_state.quiz_results = None
                    st.session_state.quiz_generation_id = (
                        int(st.session_state.get("quiz_generation_id", 0)) + 1
                    )
                    st.session_state.quiz_attempt_id = 0
                    st.toast(f"Generated {len(quiz.questions)} questions!", icon="📝")
                    st.rerun()
                except RuntimeError as err:
                    st.error(str(err))

    quiz: QuizResponse | None = st.session_state.get("quiz_data")
    if quiz is None:
        st.info(
            f"Upload study notes or enter a topic, pick how many questions you want, "
            f"and click **Generate {num_questions}-Question Quiz**."
        )
        return

    st.divider()
    st.markdown(
        f"### Quiz: {quiz.topic} ({len(quiz.questions)} Questions • {quiz.language} • {quiz.difficulty})"
    )

    gen_id = int(st.session_state.get("quiz_generation_id", 0))
    attempt_id = int(st.session_state.get("quiz_attempt_id", 0))
    with st.form(f"quiz_attempt_form_{gen_id}_{attempt_id}"):
        selected_indices: list[int | None] = []
        for idx, q in enumerate(quiz.questions):
            st.markdown(f"**Q{idx + 1}. {q.question}**")
            choice = st.radio(
                label=f"Question {idx + 1}",
                options=list(range(len(q.options))),
                index=None,
                format_func=lambda opt_idx, opts=q.options: opts[opt_idx],
                key=f"quiz_q_{gen_id}_{attempt_id}_{idx}",
                label_visibility="collapsed",
            )
            selected_indices.append(int(choice) if choice is not None else None)
            st.write("")

        submitted = st.form_submit_button(
            "Submit Quiz & Evaluate Answers",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if client is None:
            st.error("Gemini API key is required for personalized answer evaluation.")
            return

        unanswered = [idx + 1 for idx, val in enumerate(selected_indices) if val is None]
        if unanswered:
            missing_list = ", ".join(f"Q{num}" for num in unanswered)
            st.warning(f"Please select an option for all questions before submitting ({missing_list}).")
            return

        resolved_indices: list[int] = [int(val) for val in selected_indices]  # type: ignore[arg-type]
        total = len(quiz.questions)
        correct_count = 0
        weak_concepts: list[str] = []
        detailed_items: list[dict[str, object]] = []

        wrong_indices = [
            idx
            for idx, q in enumerate(quiz.questions)
            if resolved_indices[idx] != q.correct_index
        ]

        feedback_by_idx: dict[int, WrongAnswerFeedback] = {}
        if wrong_indices:
            with st.spinner(
                f"Grading quiz and preparing {quiz.language} feedback "
                f"for {len(wrong_indices)} missed question(s)..."
            ):
                for idx in wrong_indices:
                    q = quiz.questions[idx]
                    try:
                        fb, _ = client.explain_wrong_answer(
                            topic=quiz.topic,
                            language=quiz.language,
                            question=q.question,
                            options=q.options,
                            chosen_index=resolved_indices[idx],
                            correct_index=q.correct_index,
                        )
                        feedback_by_idx[idx] = fb
                    except RuntimeError as err:
                        feedback_by_idx[idx] = WrongAnswerFeedback(
                            why_wrong=f"Could not fetch detailed AI feedback: {err}",
                            correct_concept=f"Correct option: {q.options[q.correct_index]}",
                            memory_tip="Review this section in the Smart AI Tutor.",
                        )

        for idx, q in enumerate(quiz.questions):
            chosen_idx = resolved_indices[idx]
            is_correct = chosen_idx == q.correct_index
            if is_correct:
                correct_count += 1
            else:
                weak_concepts.append(q.concept_tag)

            detailed_items.append(
                {
                    "number": idx + 1,
                    "question": q.question,
                    "chosen": q.options[chosen_idx],
                    "correct": q.options[q.correct_index],
                    "concept_tag": q.concept_tag,
                    "is_correct": is_correct,
                    "feedback": feedback_by_idx.get(idx),
                }
            )

        pct = round((correct_count / max(total, 1)) * 100.0, 1)
        save_quiz_attempt(
            topic=quiz.topic,
            difficulty=quiz.difficulty,
            language=quiz.language,
            score=correct_count,
            total_questions=total,
            weak_concepts=weak_concepts,
            user_id=user_id,
        )

        st.session_state.quiz_results = {
            "score": correct_count,
            "total": total,
            "pct": pct,
            "language": quiz.language,
            "items": detailed_items,
            "celebrate": pct >= 80.0,
        }
        st.toast(f"Quiz graded: {correct_count}/{total} ({pct}%)", icon="🎯")
        st.rerun()

    results = st.session_state.get("quiz_results")
    if results is not None:
        _render_quiz_results(results)


def _render_quiz_results(results: dict[str, object]) -> None:
    """Display quiz score metrics, per-question coaching, and Clear Quiz action."""
    st.divider()
    res_head, res_action = st.columns([3.5, 1.2], vertical_alignment="center")
    res_head.markdown("### Evaluation Results")
    res_action.button(
        "Clear Quiz",
        key="clear_quiz_top_btn",
        use_container_width=True,
        on_click=_clear_quiz_attempt,
    )

    score = int(results["score"])  # type: ignore[arg-type]
    total = int(results["total"])  # type: ignore[arg-type]
    pct = float(results["pct"])  # type: ignore[arg-type]
    wrong_count = total - score

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Score", f"{score} / {total}")
    m2.metric("Accuracy", f"{pct}%")
    m3.metric("Correct", score)
    m4.metric("Needs Review", wrong_count)

    if results.get("celebrate"):
        st.balloons()
        results["celebrate"] = False

    if pct >= 80:
        st.success("Great mastery! Your quiz score has been saved to your dashboard.")
    elif pct >= 50:
        st.info("Good progress! Review the missed concepts below to strengthen your score.")
    else:
        st.warning("Let's reinforce these concepts—read the personalized coaching below.")

    items: list[dict[str, object]] = results["items"]  # type: ignore[assignment]
    for item in items:
        if item["is_correct"]:
            st.success(
                f"✅ **Q{item['number']}. {item['question']}**\n\n"
                f"Your answer: **{item['chosen']}** *(Correct — {item['concept_tag']})*"
            )
        else:
            fb: WrongAnswerFeedback | None = item["feedback"]  # type: ignore[assignment]
            with st.container(border=True):
                st.error(
                    f"❌ **Q{item['number']}. {item['question']}** *(Concept: {item['concept_tag']})*"
                )
                c1, c2 = st.columns(2)
                c1.markdown(f"**Your choice:** {item['chosen']}")
                c2.markdown(f"**Correct answer:** {item['correct']}")
                if fb is not None:
                    st.markdown(f"**Why that choice was wrong:** {fb.why_wrong}")
                    st.markdown(f"**How the concept works:** {fb.correct_concept}")
                    st.info(f"💡 **How to remember:** {fb.memory_tip}")

    st.write("")
    st.button(
        "Clear Quiz",
        key="clear_quiz_bottom_btn",
        use_container_width=True,
        on_click=_clear_quiz_attempt,
    )
