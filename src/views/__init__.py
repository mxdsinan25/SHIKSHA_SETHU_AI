"""Shared UI helpers for Shiksha Setu AI 2.0 views."""

from __future__ import annotations

import streamlit as st

from src.database import (
    get_note_by_id,
    get_uploaded_notes,
    save_uploaded_note,
    save_user_theme,
)
from src.document_parser import SUPPORTED_EXTENSIONS, DocumentParseError, parse_uploaded_file
from src.gemini_client import GeminiClient
from src.styles import DEFAULT_THEME, THEME_PRESETS


def render_color_customizer(user_id: int | None = None) -> None:
    """Render an end-user colour customiser popover at the top-right corner."""
    current = st.session_state.get("user_theme", DEFAULT_THEME.copy())
    with st.popover("🎨 Customise Colours", use_container_width=True):
        st.markdown("**Personalise Software & Dashboard Colours**")
        preset_names = [*THEME_PRESETS.keys(), "Custom"]
        saved_preset = current.get("preset_name", "Indigo & Teal")
        preset_idx = preset_names.index(saved_preset) if saved_preset in preset_names else 0

        chosen_preset = st.selectbox(
            "Theme Preset",
            options=preset_names,
            index=preset_idx,
            key="theme_preset_select",
        )

        if chosen_preset != "Custom" and chosen_preset != saved_preset:
            new_theme = THEME_PRESETS[chosen_preset].copy()
            st.session_state.user_theme = new_theme
            if user_id is not None:
                save_user_theme(user_id=user_id, **new_theme)
            st.toast(f"Applied {chosen_preset} theme!", icon="🎨")
            st.rerun()

        c1, c2 = st.columns(2)
        p_col = c1.color_picker(
            "Primary",
            value=current["primary_color"],
            key="picker_primary",
        )
        s_col = c2.color_picker(
            "Accent",
            value=current["secondary_color"],
            key="picker_secondary",
        )
        c3, c4 = st.columns(2)
        b_col = c3.color_picker(
            "Background",
            value=current["bg_color"],
            key="picker_bg",
        )
        sb_col = c4.color_picker(
            "Sidebar",
            value=current["sidebar_color"],
            key="picker_sidebar",
        )

        act1, act2 = st.columns(2)
        if act1.button("Apply", type="primary", use_container_width=True, key="apply_theme_btn"):
            custom_theme = {
                "preset_name": "Custom",
                "primary_color": p_col,
                "secondary_color": s_col,
                "bg_color": b_col,
                "sidebar_color": sb_col,
            }
            st.session_state.user_theme = custom_theme
            if user_id is not None:
                save_user_theme(user_id=user_id, **custom_theme)
            st.toast("Custom colours saved!", icon="🎨")
            st.rerun()

        if act2.button("Reset", use_container_width=True, key="reset_theme_btn"):
            reset_theme = DEFAULT_THEME.copy()
            st.session_state.user_theme = reset_theme
            if user_id is not None:
                save_user_theme(user_id=user_id, **reset_theme)
            st.toast("Reset to default colours.", icon="🔄")
            st.rerun()


def render_study_material_panel(
    key_prefix: str,
    client: GeminiClient | None = None,
    user_id: int = 1,
) -> tuple[str, str]:
    """Render an upload/select panel for text/image PDF, Word, Text, or PPTX study notes.

    Returns (notes_text, source_label).
    """
    with st.container(border=True):
        st.markdown("#### Study Material (PDF including Scanned/Images, Word, Text, PowerPoint)")
        upload_col, library_col = st.columns([3, 2])

        with upload_col:
            uploaded_file = st.file_uploader(
                "Upload your notes",
                type=list(SUPPORTED_EXTENSIONS),
                help="Supports text & scanned/image .pdf, .docx, .doc, .txt, .md, and .pptx files.",
                key=f"{key_prefix}_uploader",
                label_visibility="collapsed",
            )
            force_vision = st.checkbox(
                "Also read diagrams & handwritten images in PDF (AI Vision)",
                value=False,
                key=f"{key_prefix}_force_vision",
                help="Scanned/image-only PDFs use AI Vision automatically. Enable this for PDFs that mix typed text with important diagrams.",
            )
            if uploaded_file is not None:
                file_sig = f"{uploaded_file.name}:{uploaded_file.size}:{force_vision}"
                if st.session_state.get("last_uploaded_sig") != file_sig:
                    ocr_fn = client.extract_text_from_pdf if client is not None else None
                    with st.spinner("Reading study material (running AI Vision if scanned/image PDF)..."):
                        try:
                            uploaded_file.seek(0)
                            parsed = parse_uploaded_file(
                                uploaded_file,
                                uploaded_file.name,
                                pdf_ocr_fn=ocr_fn,
                                force_pdf_vision=force_vision,
                            )
                            note_id = save_uploaded_note(
                                filename=parsed.filename,
                                file_type=parsed.file_type,
                                unit_count=parsed.unit_count,
                                unit_label=parsed.unit_label,
                                char_count=parsed.char_count,
                                content=parsed.text,
                                user_id=user_id,
                            )
                            st.session_state.last_uploaded_sig = file_sig
                            st.session_state.active_note_id = note_id
                            st.session_state.active_note_name = parsed.filename
                            st.session_state.active_notes_text = parsed.text
                            method_tag = " via AI Vision OCR" if parsed.used_ai_vision else ""
                            st.toast(f"Loaded {parsed.filename}!", icon="📄")
                            st.success(
                                f"Loaded **{parsed.filename}** ({parsed.file_type}{method_tag}, "
                                f"{parsed.unit_count} {parsed.unit_label}, {parsed.char_count:,} chars)"
                            )
                        except DocumentParseError as err:
                            st.error(str(err))

        with library_col:
            notes_df = get_uploaded_notes(user_id=user_id)
            options: list[int] = [0]
            labels: dict[int, str] = {0: "None (Use typed topic only)"}
            if not notes_df.empty:
                for _, row in notes_df.iterrows():
                    nid = int(row["id"])
                    options.append(nid)
                    labels[nid] = (
                        f"{row['filename']} ({row['file_type']} • "
                        f"{row['unit_count']} {row['unit_label']})"
                    )

            current_id = st.session_state.get("active_note_id", 0)
            default_idx = options.index(current_id) if current_id in options else 0
            selected_id = st.selectbox(
                "Or pick from your saved notes",
                options=options,
                index=default_idx,
                format_func=lambda oid: labels[oid],
                key=f"{key_prefix}_saved_note_select",
            )
            if selected_id != current_id:
                if selected_id == 0:
                    st.session_state.active_note_id = 0
                    st.session_state.active_note_name = ""
                    st.session_state.active_notes_text = ""
                else:
                    note = get_note_by_id(selected_id, user_id=user_id)
                    if note is not None:
                        st.session_state.active_note_id = int(note["id"])
                        st.session_state.active_note_name = str(note["filename"])
                        st.session_state.active_notes_text = str(note["content"])
                        st.toast(f"Selected {note['filename']}", icon="📚")
                st.rerun()

        active_text = st.session_state.get("active_notes_text", "")
        active_name = st.session_state.get("active_note_name", "")
        if active_text:
            with st.expander(f"Preview extracted text — {active_name} ({len(active_text):,} chars)"):
                st.text_area(
                    "Extracted study content",
                    value=active_text,
                    height=180,
                    disabled=True,
                    key=f"{key_prefix}_notes_preview",
                    label_visibility="collapsed",
                )

    return active_text, active_name
