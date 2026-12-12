"""End-user authentication UI: Sign In, Create Account, and Forgot Password."""

from __future__ import annotations

import streamlit as st

from src.auth import (
    SECURITY_QUESTIONS,
    AuthError,
    authenticate_user,
    get_recovery_question,
    register_user,
    reset_password_with_answer,
)


def render_auth_view() -> None:
    """Render the end-user Sign In, Registration, and Forgot Password portal."""
    _, center_col, _ = st.columns([1, 2.2, 1])

    with center_col:
        with st.container(border=True):
            st.markdown("### Student Portal")
            st.caption(
                "Sign in with your name/username and password to access your personal "
                "study notes, AI tutor, quizzes, and progress history."
            )

            login_tab, signup_tab, forgot_tab = st.tabs(
                ["Sign In", "Create Account", "Forgot Password"]
            )

            with login_tab:
                with st.form("signin_form"):
                    identifier = st.text_input(
                        "Name or Username",
                        placeholder="Enter your full name or username",
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                    )
                    submitted = st.form_submit_button(
                        "Sign In",
                        type="primary",
                        use_container_width=True,
                    )

                if submitted:
                    try:
                        user = authenticate_user(identifier, password)
                        st.session_state.current_user = user
                        st.session_state.active_note_id = 0
                        st.session_state.active_note_name = ""
                        st.session_state.active_notes_text = ""
                        st.session_state.tutor_explanation = ""
                        st.session_state.tutor_chat = []
                        st.session_state.quiz_data = None
                        st.session_state.quiz_results = None
                        st.toast(f"Welcome back, {user['full_name']}!", icon="🎓")
                        st.rerun()
                    except AuthError as err:
                        st.error(str(err))

            with signup_tab:
                with st.form("signup_form"):
                    full_name = st.text_input(
                        "Full Name",
                        placeholder="e.g., Ananya Sharma",
                    )
                    username = st.text_input(
                        "Username",
                        placeholder="e.g., ananya25 (no spaces)",
                    )
                    pw_col1, pw_col2 = st.columns(2)
                    new_pw = pw_col1.text_input(
                        "Password",
                        type="password",
                        placeholder="Min 6 characters",
                    )
                    confirm_pw = pw_col2.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter password",
                    )
                    sec_q = st.selectbox(
                        "Security Question (for password recovery)",
                        options=SECURITY_QUESTIONS,
                    )
                    sec_a = st.text_input(
                        "Security Answer",
                        placeholder="Remember this in case you forget your password",
                    )
                    register_clicked = st.form_submit_button(
                        "Create Account",
                        type="primary",
                        use_container_width=True,
                    )

                if register_clicked:
                    if new_pw != confirm_pw:
                        st.error("Passwords do not match.")
                    else:
                        try:
                            user = register_user(
                                full_name=full_name,
                                username=username,
                                password=new_pw,
                                security_question=sec_q,
                                security_answer=sec_a,
                            )
                            st.session_state.current_user = user
                            st.toast(f"Account created! Welcome, {user['full_name']}!", icon="✨")
                            st.balloons()
                            st.rerun()
                        except AuthError as err:
                            st.error(str(err))

            with forgot_tab:
                st.caption("Recover your account using your registered security question.")
                lookup_col, btn_col = st.columns([3, 1])
                recovery_id = lookup_col.text_input(
                    "Name or Username",
                    value=st.session_state.get("recovery_identifier", ""),
                    placeholder="Enter your name or username",
                    key="forgot_lookup_input",
                )
                if btn_col.button("Find Account", use_container_width=True):
                    try:
                        question = get_recovery_question(recovery_id)
                        st.session_state.recovery_identifier = recovery_id.strip()
                        st.session_state.recovery_question = question
                        st.toast("Account found! Answer your security question below.", icon="🔑")
                    except AuthError as err:
                        st.session_state.recovery_question = ""
                        st.error(str(err))

                loaded_question = st.session_state.get("recovery_question", "")
                if loaded_question:
                    st.info(f"**Security Question:** {loaded_question}")
                    with st.form("reset_password_form"):
                        sec_answer = st.text_input(
                            "Your Security Answer",
                            placeholder="Enter the answer you set during sign up",
                        )
                        reset_pw1 = st.text_input(
                            "New Password",
                            type="password",
                            placeholder="Minimum 6 characters",
                        )
                        reset_pw2 = st.text_input(
                            "Confirm New Password",
                            type="password",
                            placeholder="Re-enter new password",
                        )
                        reset_clicked = st.form_submit_button(
                            "Reset Password",
                            type="primary",
                            use_container_width=True,
                        )

                    if reset_clicked:
                        if reset_pw1 != reset_pw2:
                            st.error("New passwords do not match.")
                        else:
                            try:
                                username_reset = reset_password_with_answer(
                                    identifier=st.session_state.get("recovery_identifier", recovery_id),
                                    security_answer=sec_answer,
                                    new_password=reset_pw1,
                                )
                                st.session_state.recovery_question = ""
                                st.session_state.recovery_identifier = ""
                                st.success(
                                    f"Password updated for **{username_reset}**! "
                                    "You can now sign in on the **Sign In** tab."
                                )
                                st.toast("Password reset successful!", icon="✅")
                            except AuthError as err:
                                st.error(str(err))
