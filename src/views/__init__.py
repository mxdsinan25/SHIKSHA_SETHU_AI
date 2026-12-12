"""Shared UI helpers for Shiksha Setu AI 2.0 views."""

from __future__ import annotations

import streamlit as st

from src.database import get_note_by_id, get_uploaded_notes, save_uploaded_note
from src.document_parser import SUPPORTED_EXTENSIONS, DocumentParseError, parse_uploaded_file


def render_study_material_panel(key_prefix: str) -> tuple[str, str]:
    """Render an upload/select panel for PDF, Word, Text, or PPTX study notes.

    Returns (notes_text, source_label).
    """
    with st.container(border=True):
        st.markdown("#### Study Material (PDF, Word, Text, PowerPoint)")
        upload_col, library_col = st.columns([3, 2])

        with upload_col:
            uploaded_file = st.file_uploader(
                "Upload your notes",
                type=list(SUPPORTED_EXTENSIONS),
                help="Supports .pdf, .docx, .doc, .txt, .md, and .pptx files.",
                key=f"{key_prefix}_uploader",
                label_visibility="collapsed",
            )
            if uploaded_file is not None:
                file_sig = f"{uploaded_file.name}:{uploaded_file.size}"
                if st.session_state.get("last_uploaded_sig") != file_sig:
                    try:
                        parsed = parse_uploaded_file(uploaded_file, uploaded_file.name)
                        note_id = save_uploaded_note(
                            filename=parsed.filename,
                            file_type=parsed.file_type,
                            unit_count=parsed.unit_count,
                            unit_label=parsed.unit_label,
                            char_count=parsed.char_count,
                            content=parsed.text,
                        )
                        st.session_state.last_uploaded_sig = file_sig
                        st.session_state.active_note_id = note_id
                        st.session_state.active_note_name = parsed.filename
                        st.session_state.active_notes_text = parsed.text
                        st.success(
                            f"Loaded **{parsed.filename}** ({parsed.file_type}, "
                            f"{parsed.unit_count} {parsed.unit_label}, {parsed.char_count:,} chars)"
                        )
                    except DocumentParseError as err:
                        st.error(str(err))

        with library_col:
            notes_df = get_uploaded_notes()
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
                    note = get_note_by_id(selected_id)
                    if note is not None:
                        st.session_state.active_note_id = int(note["id"])
                        st.session_state.active_note_name = str(note["filename"])
                        st.session_state.active_notes_text = str(note["content"])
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
