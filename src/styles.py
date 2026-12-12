"""Aesthetic colour palette, layered background textures, and click animations."""

from __future__ import annotations

import streamlit as st

DEFAULT_THEME: dict[str, str] = {
    "preset_name": "Indigo & Teal",
    "primary_color": "#4338CA",
    "secondary_color": "#0F766E",
    "bg_color": "#F7F5F0",
    "sidebar_color": "#1E1B4B",
}

THEME_PRESETS: dict[str, dict[str, str]] = {
    "Indigo & Teal": {
        "preset_name": "Indigo & Teal",
        "primary_color": "#4338CA",
        "secondary_color": "#0F766E",
        "bg_color": "#F7F5F0",
        "sidebar_color": "#1E1B4B",
    },
    "Sunset & Plum": {
        "preset_name": "Sunset & Plum",
        "primary_color": "#BE185D",
        "secondary_color": "#D97706",
        "bg_color": "#FDF8F4",
        "sidebar_color": "#3B0764",
    },
    "Emerald & Gold": {
        "preset_name": "Emerald & Gold",
        "primary_color": "#047857",
        "secondary_color": "#B45309",
        "bg_color": "#F4F8F5",
        "sidebar_color": "#064E3B",
    },
    "Oceanic Slate": {
        "preset_name": "Oceanic Slate",
        "primary_color": "#0369A1",
        "secondary_color": "#4F46E5",
        "bg_color": "#F2F6FA",
        "sidebar_color": "#0F172A",
    },
}


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert #RRGGBB hex string to (r, g, b) tuple."""
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        return (67, 56, 202)
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def _is_dark(hex_color: str) -> bool:
    """Return True if a hex colour is perceptually dark."""
    r, g, b = _hex_to_rgb(hex_color)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return luminance < 0.54


def _rgba(hex_color: str, alpha: float) -> str:
    """Return CSS rgba(...) string from hex color and alpha."""
    r, g, b = _hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha:.3f})"


def inject_aesthetic_theme(theme_colors: dict[str, str] | None = None) -> None:
    """Inject full-software theme CSS, layered textures, and click animations."""
    cfg = {**DEFAULT_THEME, **(theme_colors or {})}
    primary = cfg["primary_color"]
    secondary = cfg["secondary_color"]
    bg = cfg["bg_color"]
    sidebar = cfg["sidebar_color"]

    bg_dark = _is_dark(bg)
    sidebar_dark = _is_dark(sidebar)

    main_text = "#F8FAFC" if bg_dark else "#1E1B4B"
    muted_text = "#CBD5E1" if bg_dark else "#475569"
    card_bg = "rgba(15, 23, 42, 0.78)" if bg_dark else "rgba(255, 255, 255, 0.86)"
    input_bg = "rgba(30, 41, 59, 0.85)" if bg_dark else "rgba(255, 255, 255, 0.94)"
    tab_bg = "rgba(30, 41, 59, 0.70)" if bg_dark else "rgba(255, 255, 255, 0.70)"
    secondary_btn_bg = "rgba(30, 41, 59, 0.88)" if bg_dark else "rgba(255, 255, 255, 0.92)"
    popover_bg = "#1E293B" if bg_dark else "#FFFFFF"
    grid_dot = "rgba(255, 255, 255, 0.08)" if bg_dark else _rgba(primary, 0.09)

    sb_text = "#EEF2FF" if sidebar_dark else "#0F172A"
    sb_card_bg = "rgba(255, 255, 255, 0.10)" if sidebar_dark else "rgba(15, 23, 42, 0.06)"
    sb_border = "rgba(255, 255, 255, 0.18)" if sidebar_dark else "rgba(15, 23, 42, 0.16)"
    sb_hover_bg = "rgba(255, 255, 255, 0.18)" if sidebar_dark else "rgba(15, 23, 42, 0.12)"

    css = f"""
<style>
    /* Override Streamlit global theme CSS variables across the entire software */
    :root, .stApp {{
        --primary-color: {primary};
        --background-color: {bg};
        --secondary-background-color: {_rgba(primary, 0.08)};
        --text-color: {main_text};
    }}

    @keyframes fadeSlideUp {{
        0% {{ opacity: 0; transform: translateY(10px) scale(0.992); }}
        100% {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}

    @keyframes gradientShift {{
        0% {{ background-position: 0% 50%; }}
        50% {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
    }}

    @keyframes softPop {{
        0% {{ opacity: 0; transform: scale(0.95); }}
        100% {{ opacity: 1; transform: scale(1); }}
    }}

    /* Full-canvas background + textured dot-matrix and diagonal weave */
    .stApp,
    [data-testid="stAppViewContainer"] {{
        background-color: {bg} !important;
        color: {main_text} !important;
        background-image:
            radial-gradient(circle at 12% 14%, {_rgba(primary, 0.12)} 0%, transparent 42%),
            radial-gradient(circle at 88% 18%, {_rgba(secondary, 0.12)} 0%, transparent 40%),
            radial-gradient(circle at 75% 88%, {_rgba(primary, 0.07)} 0%, transparent 44%),
            radial-gradient({grid_dot} 1px, transparent 1px),
            repeating-linear-gradient(
                135deg,
                {_rgba(primary, 0.024)} 0px,
                {_rgba(primary, 0.024)} 1px,
                transparent 1px,
                transparent 14px
            ) !important;
        background-size: 100% 100%, 100% 100%, 100% 100%, 22px 22px, 28px 28px !important;
        background-attachment: fixed !important;
    }}

    [data-testid="stMainBlockContainer"] {{
        padding-top: 2.25rem;
        animation: fadeSlideUp 0.42s cubic-bezier(0.22, 1, 0.36, 1);
    }}

    [data-testid="stMainBlockContainer"] h1,
    [data-testid="stMainBlockContainer"] h2,
    [data-testid="stMainBlockContainer"] h3,
    [data-testid="stMainBlockContainer"] h4,
    [data-testid="stMainBlockContainer"] p,
    [data-testid="stMainBlockContainer"] span,
    [data-testid="stMainBlockContainer"] label,
    [data-testid="stMainBlockContainer"] li {{
        color: {main_text};
    }}

    [data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"] p {{
        color: {muted_text} !important;
    }}

    /* Clean transparent header that never blurs cards beneath it */
    [data-testid="stHeader"] {{
        background: transparent !important;
        backdrop-filter: none !important;
    }}

    /* Textured customisable sidebar */
    [data-testid="stSidebar"] {{
        background:
            radial-gradient(circle at 20% 10%, {_rgba(secondary, 0.22)} 0%, transparent 48%),
            radial-gradient(circle at 85% 85%, {_rgba(primary, 0.24)} 0%, transparent 48%),
            linear-gradient(175deg, {sidebar} 0%, {_rgba(sidebar, 0.94)} 100%) !important;
        border-right: 1px solid {sb_border};
    }}

    [data-testid="stSidebar"] * {{
        color: {sb_text};
    }}

    /* Prevent bright white rectangular alert boxes inside sidebar */
    [data-testid="stSidebar"] [data-testid="stAlert"] {{
        background: {sb_card_bg} !important;
        border: 1px solid {sb_border} !important;
        color: {sb_text} !important;
        backdrop-filter: blur(8px);
    }}

    .sidebar-glass-pill {{
        background: {sb_card_bg};
        border: 1px solid {sb_border};
        border-left: 3px solid {secondary};
        border-radius: 10px;
        padding: 0.6rem 0.8rem;
        margin: 0.45rem 0;
        font-size: 0.88rem;
        color: {sb_text};
        backdrop-filter: blur(8px);
        animation: fadeSlideUp 0.3s ease-out;
    }}

    [data-testid="stSidebar"] [data-testid="stMetric"] {{
        background: {sb_card_bg};
        border: 1px solid {sb_border};
        border-radius: 12px;
        padding: 0.6rem 0.75rem;
        backdrop-filter: blur(6px);
    }}

    /* Animated sidebar navigation pills + active accent */
    [data-testid="stSidebar"] [role="radiogroup"] label {{
        background: {sb_card_bg};
        border: 1px solid {sb_border};
        border-radius: 10px;
        padding: 0.5rem 0.75rem;
        margin-bottom: 0.35rem;
        transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.2s ease,
                    border-color 0.2s ease;
        cursor: pointer;
    }}

    [data-testid="stSidebar"] [role="radiogroup"] label:hover {{
        background: {sb_hover_bg};
        border-color: {_rgba(secondary, 0.75)};
        transform: translateX(4px);
    }}

    [data-testid="stSidebar"] [role="radiogroup"] label:active {{
        transform: scale(0.96) translateX(2px);
        background: {_rgba(secondary, 0.32)};
    }}

    /* Radio & Checkbox accent colours across software */
    [data-testid="stRadio"] input:checked + div,
    [data-testid="stCheckbox"] input:checked + div {{
        background-color: {primary} !important;
        border-color: {primary} !important;
    }}

    /* Animated hero banner using user's selected gradient */
    .shiksha-banner {{
        position: relative;
        overflow: hidden;
        background: linear-gradient(125deg, {sidebar} 0%, {primary} 48%, {secondary} 100%);
        background-size: 200% 200%;
        animation: gradientShift 12s ease infinite, fadeSlideUp 0.45s ease-out;
        color: #FFFFFF;
        padding: 1.15rem 1.55rem;
        border-radius: 16px;
        margin-bottom: 1rem;
        box-shadow: 0 12px 28px -8px {_rgba(primary, 0.34)};
        border: 1px solid rgba(255, 255, 255, 0.18);
    }}

    .shiksha-banner::after {{
        content: "";
        position: absolute;
        inset: 0;
        background-image: radial-gradient(rgba(255, 255, 255, 0.14) 1px, transparent 1px);
        background-size: 16px 16px;
        pointer-events: none;
        opacity: 0.45;
    }}

    .shiksha-banner h1 {{
        position: relative;
        margin: 0;
        font-size: 1.78rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #FFFFFF !important;
    }}

    .shiksha-banner p {{
        position: relative;
        margin: 0.28rem 0 0 0;
        opacity: 0.94;
        font-size: 0.96rem;
        color: #EEF2FF !important;
    }}

    /* Frosted glass card containers, charts, tables & expanders */
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"],
    [data-testid="stDataFrame"] {{
        background: {card_bg};
        backdrop-filter: blur(10px);
        border: 1px solid {_rgba(primary, 0.18)} !important;
        border-radius: 14px !important;
        box-shadow: 0 6px 20px -6px {_rgba(primary, 0.10)};
        animation: fadeSlideUp 0.35s ease-out;
        transition: box-shadow 0.25s ease, border-color 0.25s ease;
    }}

    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        border-color: {_rgba(primary, 0.34)} !important;
        box-shadow: 0 10px 26px -8px {_rgba(primary, 0.18)};
    }}

    /* Theme-aware inputs, textareas, and selectboxes */
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div,
    [data-baseweb="select"] > div {{
        background-color: {input_bg} !important;
        border-color: {_rgba(primary, 0.25)} !important;
        color: {main_text} !important;
        border-radius: 10px !important;
    }}

    [data-baseweb="input"] input,
    [data-baseweb="textarea"] textarea,
    [data-baseweb="select"] span {{
        color: {main_text} !important;
    }}

    [data-baseweb="input"]:focus-within > div,
    [data-baseweb="textarea"]:focus-within > div,
    [data-baseweb="select"]:focus-within > div {{
        border-color: {primary} !important;
        box-shadow: 0 0 0 2px {_rgba(primary, 0.20)} !important;
    }}

    /* Popover customiser panel styling */
    [data-testid="stPopoverBody"] {{
        background: {popover_bg} !important;
        border: 1px solid {_rgba(primary, 0.26)} !important;
        border-radius: 14px !important;
        box-shadow: 0 18px 40px -10px {_rgba(primary, 0.28)} !important;
        color: {main_text} !important;
    }}

    /* Metric cards with pop-in & hover lift */
    [data-testid="stMainBlockContainer"] [data-testid="stMetric"] {{
        background: {card_bg};
        border: 1px solid {_rgba(primary, 0.18)};
        border-top: 3px solid {primary};
        border-radius: 14px;
        padding: 0.85rem 1rem;
        box-shadow: 0 4px 14px -4px {_rgba(primary, 0.10)};
        animation: softPop 0.35s cubic-bezier(0.22, 1, 0.36, 1);
        transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.2s ease,
                    border-color 0.2s ease;
    }}

    [data-testid="stMainBlockContainer"] [data-testid="stMetric"]:hover {{
        transform: translateY(-3px);
        border-color: {_rgba(secondary, 0.50)};
        box-shadow: 0 10px 22px -6px {_rgba(secondary, 0.22)};
    }}

    /* Tactile click ripple + spring press on EVERY button & popover trigger */
    .stButton > button,
    [data-testid="stFormSubmitButton"] > button,
    .stDownloadButton > button,
    [data-testid="stPopover"] > button {{
        position: relative;
        overflow: hidden;
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s ease,
                    background 0.22s ease,
                    border-color 0.22s ease !important;
    }}

    .stButton > button::after,
    [data-testid="stFormSubmitButton"] > button::after,
    .stDownloadButton > button::after,
    [data-testid="stPopover"] > button::after {{
        content: "";
        position: absolute;
        inset: 0;
        background: radial-gradient(circle, rgba(255, 255, 255, 0.45) 10%, transparent 65%);
        transform: scale(0);
        opacity: 0;
        transition: transform 0.45s ease-out, opacity 0.45s ease-out;
        pointer-events: none;
    }}

    .stButton > button:active::after,
    [data-testid="stFormSubmitButton"] > button:active::after,
    .stDownloadButton > button:active::after,
    [data-testid="stPopover"] > button:active::after {{
        transform: scale(2.6);
        opacity: 0.55;
        transition: 0s;
    }}

    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button[kind="primary"] {{
        background: linear-gradient(135deg, {primary} 0%, {secondary} 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        box-shadow: 0 6px 16px -4px {_rgba(primary, 0.42)};
    }}

    .stButton > button[kind="primary"] *,
    [data-testid="stFormSubmitButton"] > button[kind="primary"] * {{
        color: #FFFFFF !important;
    }}

    .stButton > button[kind="primary"]:hover,
    [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {{
        transform: translateY(-2px);
        box-shadow: 0 10px 22px -4px {_rgba(secondary, 0.46)};
    }}

    .stButton > button[kind="secondary"],
    [data-testid="stFormSubmitButton"] > button[kind="secondary"],
    [data-testid="stPopover"] > button {{
        background: {secondary_btn_bg} !important;
        border: 1px solid {_rgba(primary, 0.28)} !important;
        color: {main_text} !important;
    }}

    .stButton > button[kind="secondary"]:hover,
    [data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover,
    [data-testid="stPopover"] > button:hover {{
        transform: translateY(-2px);
        border-color: {primary} !important;
        box-shadow: 0 6px 14px -4px {_rgba(primary, 0.24)};
    }}

    [data-testid="stSidebar"] .stButton > button {{
        background: {sb_card_bg} !important;
        color: {sb_text} !important;
        border: 1px solid {sb_border} !important;
    }}

    [data-testid="stSidebar"] .stButton > button:hover {{
        background: {sb_hover_bg} !important;
        border-color: {_rgba(secondary, 0.75)} !important;
    }}

    .stButton > button:active,
    [data-testid="stFormSubmitButton"] > button:active,
    .stDownloadButton > button:active,
    [data-testid="stPopover"] > button:active {{
        transform: scale(0.95) translateY(0px) !important;
    }}

    /* Animated tabs + active underline indicator */
    [data-baseweb="tab-list"] {{
        gap: 0.4rem;
        background: {tab_bg};
        padding: 0.35rem;
        border-radius: 12px;
        border: 1px solid {_rgba(primary, 0.16)};
    }}

    [data-baseweb="tab-highlight"] {{
        background-color: {primary} !important;
    }}

    [data-baseweb="tab"] {{
        border-radius: 8px !important;
        padding: 0.45rem 0.9rem !important;
        transition: transform 0.16s ease, background-color 0.2s ease, color 0.2s ease !important;
    }}

    [data-baseweb="tab"]:hover {{
        background-color: {_rgba(primary, 0.10)} !important;
    }}

    [data-baseweb="tab"]:active {{
        transform: scale(0.96) !important;
    }}

    [data-baseweb="tab"][aria-selected="true"] {{
        background: linear-gradient(135deg, {_rgba(primary, 0.18)}, {_rgba(secondary, 0.18)}) !important;
        color: {main_text} !important;
        font-weight: 700 !important;
    }}

    /* File uploader dropzone */
    [data-testid="stFileUploaderDropzone"] {{
        background: {card_bg} !important;
        border: 1.5px dashed {_rgba(primary, 0.40)} !important;
        border-radius: 12px !important;
        transition: border-color 0.2s ease, transform 0.18s ease, box-shadow 0.2s ease !important;
    }}

    [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: {secondary} !important;
        box-shadow: 0 6px 18px -6px {_rgba(secondary, 0.26)};
        transform: translateY(-1px);
    }}

    [data-testid="stFileUploaderDropzone"]:active {{
        transform: scale(0.985);
    }}

    /* Radio options click animation */
    [data-testid="stMainBlockContainer"] [role="radiogroup"] label {{
        background: {card_bg};
        border: 1px solid {_rgba(primary, 0.16)};
        border-radius: 10px;
        padding: 0.45rem 0.75rem;
        margin-bottom: 0.35rem;
        transition: transform 0.15s ease, border-color 0.2s ease, background-color 0.2s ease;
    }}

    [data-testid="stMainBlockContainer"] [role="radiogroup"] label:hover {{
        border-color: {_rgba(primary, 0.45)};
        background: {_rgba(primary, 0.08)};
        transform: translateX(3px);
    }}

    [data-testid="stMainBlockContainer"] [role="radiogroup"] label:active {{
        transform: scale(0.98);
    }}

    /* Alerts & chat messages smooth entrance */
    [data-testid="stAlert"],
    [data-testid="stChatMessage"] {{
        animation: fadeSlideUp 0.32s cubic-bezier(0.22, 1, 0.36, 1);
        border-radius: 12px !important;
    }}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)
