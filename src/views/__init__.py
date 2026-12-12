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


def sync_theme_state(theme_dict: dict[str, str]) -> None:
    """Synchronize user_theme and all theme-picker widget keys in session state."""
    clean = {**DEFAULT_THEME, **theme_dict}
    st.session_state.user_theme = clean
    st.session_state.theme_preset_select = clean["preset_name"]
    st.session_state.picker_primary = clean["primary_color"]
    st.session_state.picker_secondary = clean["secondary_color"]
    st.session_state.picker_bg = clean["bg_color"]
    st.session_state.picker_sidebar = clean["sidebar_color"]


def _on_preset_change(user_id: int | None) -> None:
    """Apply a theme preset immediately across all widgets and SQLite."""
    chosen = st.session_state.get("theme_preset_select", DEFAULT_THEME["preset_name"])
    if chosen in THEME_PRESETS:
        new_theme = THEME_PRESETS[chosen].copy()
        sync_theme_state(new_theme)
        if user_id is not None:
            save_user_theme(user_id=user_id, **new_theme)
        st.toast(f"Theme changed to {chosen}!", icon="🎨")


def _on_color_picker_change(user_id: int | None) -> None:
    """Apply custom picked colours immediately across the whole software."""
    custom_theme = {
        "preset_name": "Custom",
        "primary_color": st.session_state.get("picker_primary", DEFAULT_THEME["primary_color"]),
        "secondary_color": st.session_state.get("picker_secondary", DEFAULT_THEME["secondary_color"]),
        "bg_color": st.session_state.get("picker_bg", DEFAULT_THEME["bg_color"]),
        "sidebar_color": st.session_state.get("picker_sidebar", DEFAULT_THEME["sidebar_color"]),
    }
    sync_theme_state(custom_theme)
    if user_id is not None:
        save_user_theme(user_id=user_id, **custom_theme)
    st.toast("Software colours updated!", icon="🎨")


def _on_reset_theme(user_id: int | None) -> None:
    """Reset theme to the default Indigo & Teal palette."""
    reset_theme = DEFAULT_THEME.copy()
    sync_theme_state(reset_theme)
    if user_id is not None:
        save_user_theme(user_id=user_id, **reset_theme)
    st.toast("Reset to default colours.", icon="🔄")


def render_color_customizer(user_id: int | None = None) -> None:
    """Render an end-user colour customiser popover at the top-right corner."""
    current = st.session_state.get("user_theme", DEFAULT_THEME.copy())
    for widget_key, theme_key in (
        ("theme_preset_select", "preset_name"),
        ("picker_primary", "primary_color"),
        ("picker_secondary", "secondary_color"),
        ("picker_bg", "bg_color"),
        ("picker_sidebar", "sidebar_color"),
    ):
        if widget_key not in st.session_state:
            st.session_state[widget_key] = current.get(theme_key, DEFAULT_THEME[theme_key])

    with st.popover("🎨 Customise Colours", use_container_width=True):
        st.markdown("**Personalise Software & Dashboard Colours**")
        st.caption("Pick a preset or any custom colour below—changes apply immediately.")
        preset_names = [*THEME_PRESETS.keys(), "Custom"]

        st.selectbox(
            "Theme Preset",
            options=preset_names,
            key="theme_preset_select",
            on_change=_on_preset_change,
            args=(user_id,),
        )

        c1, c2 = st.columns(2)
        c1.color_picker(
            "Primary",
            key="picker_primary",
            on_change=_on_color_picker_change,
            args=(user_id,),
        )
        c2.color_picker(
            "Accent",
            key="picker_secondary",
            on_change=_on_color_picker_change,
            args=(user_id,),
        )
        c3, c4 = st.columns(2)
        c3.color_picker(
            "Background",
            key="picker_bg",
            on_change=_on_color_picker_change,
            args=(user_id,),
        )
        c4.color_picker(
            "Sidebar",
            key="picker_sidebar",
            on_change=_on_color_picker_change,
            args=(user_id,),
        )

        st.button(
            "Reset to Default Theme",
            use_container_width=True,
            key="reset_theme_btn",
            on_click=_on_reset_theme,
            args=(user_id,),
        )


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
            options: list[int] = []
            labels: dict[int, str] = {}
            if not notes_df.empty:
                for _, row in notes_df.iterrows():
                    nid = int(row["id"])
                    options.append(nid)
                    labels[nid] = (
                        f"{row['filename']} ({row['file_type']} • "
                        f"{row['unit_count']} {row['unit_label']})"
                    )

            current_id = int(st.session_state.get("active_note_id", 0) or 0)
            default_idx = options.index(current_id) if current_id in options else None
            selected_id = st.selectbox(
                "Or pick from your saved notes",
                options=options,
                index=default_idx,
                placeholder="Select a saved note (blank)...",
                format_func=lambda oid: labels[oid],
                key=f"{key_prefix}_saved_note_select",
            )
            if selected_id is None and current_id != 0:
                st.session_state.active_note_id = 0
                st.session_state.active_note_name = ""
                st.session_state.active_notes_text = ""
                st.rerun()
            elif selected_id is not None and selected_id != current_id:
                note = get_note_by_id(int(selected_id), user_id=user_id)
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
