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
    """Inject layered textures, custom colours, and click animations."""
    cfg = {**DEFAULT_THEME, **(theme_colors or {})}
    primary = cfg["primary_color"]
    secondary = cfg["secondary_color"]
    bg = cfg["bg_color"]
    sidebar = cfg["sidebar_color"]

    bg_dark = _is_dark(bg)
    sidebar_dark = _is_dark(sidebar)

    main_text = "#F8FAFC" if bg_dark else "#1E1B4B"
    muted_text = "#CBD5E1" if bg_dark else "#475569"
    card_bg = "rgba(15, 23, 42, 0.72)" if bg_dark else "rgba(255, 255, 255, 0.84)"
    tab_bg = "rgba(30, 41, 59, 0.65)" if bg_dark else "rgba(255, 255, 255, 0.65)"
    secondary_btn_bg = "rgba(30, 41, 59, 0.85)" if bg_dark else "rgba(255, 255, 255, 0.90)"
    grid_dot = "rgba(255, 255, 255, 0.08)" if bg_dark else _rgba(primary, 0.09)

    sb_text = "#EEF2FF" if sidebar_dark else "#0F172A"
    sb_card_bg = "rgba(255, 255, 255, 0.08)" if sidebar_dark else "rgba(15, 23, 42, 0.06)"
    sb_border = "rgba(255, 255, 255, 0.16)" if sidebar_dark else "rgba(15, 23, 42, 0.14)"
    sb_hover_bg = "rgba(255, 255, 255, 0.16)" if sidebar_dark else "rgba(15, 23, 42, 0.10)"

    css = f"""
<style>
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

    /* Textured background canvas reacting to user's selected colours */
    [data-testid="stAppViewContainer"] {{
        background-color: {bg};
        color: {main_text};
        background-image:
            radial-gradient(circle at 12% 14%, {_rgba(primary, 0.10)} 0%, transparent 40%),
            radial-gradient(circle at 88% 18%, {_rgba(secondary, 0.10)} 0%, transparent 38%),
            radial-gradient(circle at 75% 88%, {_rgba(primary, 0.06)} 0%, transparent 42%),
            radial-gradient({grid_dot} 1px, transparent 1px),
            repeating-linear-gradient(
                135deg,
                {_rgba(primary, 0.022)} 0px,
                {_rgba(primary, 0.022)} 1px,
                transparent 1px,
                transparent 14px
            );
        background-size: 100% 100%, 100% 100%, 100% 100%, 22px 22px, 28px 28px;
        background-attachment: fixed;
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
    [data-testid="stMainBlockContainer"] label {{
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
            radial-gradient(circle at 20% 10%, {_rgba(secondary, 0.20)} 0%, transparent 48%),
            radial-gradient(circle at 85% 85%, {_rgba(primary, 0.22)} 0%, transparent 48%),
            linear-gradient(175deg, {sidebar} 0%, {_rgba(sidebar, 0.94)} 100%);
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

    /* Animated sidebar navigation pills */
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
        border-color: {_rgba(secondary, 0.65)};
        transform: translateX(4px);
    }}

    [data-testid="stSidebar"] [role="radiogroup"] label:active {{
        transform: scale(0.96) translateX(2px);
        background: {_rgba(secondary, 0.30)};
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
        box-shadow: 0 12px 28px -8px {_rgba(primary, 0.32)};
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

    /* Frosted glass card containers */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {card_bg};
        backdrop-filter: blur(10px);
        border: 1px solid {_rgba(primary, 0.16)};
        border-radius: 14px !important;
        box-shadow: 0 6px 20px -6px {_rgba(primary, 0.10)};
        animation: fadeSlideUp 0.35s ease-out;
        transition: box-shadow 0.25s ease, border-color 0.25s ease;
    }}

    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        border-color: {_rgba(primary, 0.30)};
        box-shadow: 0 10px 26px -8px {_rgba(primary, 0.16)};
    }}

    /* Metric cards with pop-in & hover lift */
    [data-testid="stMainBlockContainer"] [data-testid="stMetric"] {{
        background: {card_bg};
        border: 1px solid {_rgba(primary, 0.16)};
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
        border-color: {_rgba(secondary, 0.45)};
        box-shadow: 0 10px 22px -6px {_rgba(secondary, 0.20)};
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
        box-shadow: 0 6px 16px -4px {_rgba(primary, 0.40)};
    }}

    .stButton > button[kind="primary"]:hover,
    [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {{
        transform: translateY(-2px);
        box-shadow: 0 10px 22px -4px {_rgba(secondary, 0.45)};
    }}

    .stButton > button[kind="secondary"],
    [data-testid="stFormSubmitButton"] > button[kind="secondary"],
    [data-testid="stPopover"] > button {{
        background: {secondary_btn_bg} !important;
        border: 1px solid {_rgba(primary, 0.26)} !important;
        color: {main_text} !important;
    }}

    .stButton > button[kind="secondary"]:hover,
    [data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover,
    [data-testid="stPopover"] > button:hover {{
        transform: translateY(-2px);
        border-color: {primary} !important;
        box-shadow: 0 6px 14px -4px {_rgba(primary, 0.22)};
    }}

    [data-testid="stSidebar"] .stButton > button {{
        background: {sb_card_bg} !important;
        color: {sb_text} !important;
        border: 1px solid {sb_border} !important;
    }}

    [data-testid="stSidebar"] .stButton > button:hover {{
        background: {sb_hover_bg} !important;
        border-color: {_rgba(secondary, 0.70)} !important;
    }}

    .stButton > button:active,
    [data-testid="stFormSubmitButton"] > button:active,
    .stDownloadButton > button:active,
    [data-testid="stPopover"] > button:active {{
        transform: scale(0.95) translateY(0px) !important;
    }}

    /* Animated tabs */
    [data-baseweb="tab-list"] {{
        gap: 0.4rem;
        background: {tab_bg};
        padding: 0.35rem;
        border-radius: 12px;
        border: 1px solid {_rgba(primary, 0.14)};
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
        border: 1.5px dashed {_rgba(primary, 0.38)} !important;
        border-radius: 12px !important;
        transition: border-color 0.2s ease, transform 0.18s ease, box-shadow 0.2s ease !important;
    }}

    [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: {secondary} !important;
        box-shadow: 0 6px 18px -6px {_rgba(secondary, 0.24)};
        transform: translateY(-1px);
    }}

    [data-testid="stFileUploaderDropzone"]:active {{
        transform: scale(0.985);
    }}

    /* Radio options click animation */
    [data-testid="stMainBlockContainer"] [role="radiogroup"] label {{
        background: {card_bg};
        border: 1px solid {_rgba(primary, 0.14)};
        border-radius: 10px;
        padding: 0.45rem 0.75rem;
        margin-bottom: 0.35rem;
        transition: transform 0.15s ease, border-color 0.2s ease, background-color 0.2s ease;
    }}

    [data-testid="stMainBlockContainer"] [role="radiogroup"] label:hover {{
        border-color: {_rgba(primary, 0.42)};
        background: {_rgba(primary, 0.08)};
        transform: translateX(3px);
    }}

    [data-testid="stMainBlockContainer"] [role="radiogroup"] label:active {{
        transform: scale(0.98);
    }}

    /* Alerts & chat messages smooth entrance */
    [data-testid="stAlert"],
    [data-testid="stChatMessage"],
    [data-testid="stExpander"] {{
        animation: fadeSlideUp 0.32s cubic-bezier(0.22, 1, 0.36, 1);
        border-radius: 12px !important;
    }}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)
