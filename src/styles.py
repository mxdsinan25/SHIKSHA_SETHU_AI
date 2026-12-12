"""Aesthetic colour palette, layered background textures, and click animations."""

from __future__ import annotations

import streamlit as st

AESTHETIC_THEME_CSS = """
<style>
    @keyframes fadeSlideUp {
        0% {
            opacity: 0;
            transform: translateY(10px) scale(0.992);
        }
        100% {
            opacity: 1;
            transform: translateY(0) scale(1);
        }
    }

    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    @keyframes softPop {
        0% {
            opacity: 0;
            transform: scale(0.95);
        }
        100% {
            opacity: 1;
            transform: scale(1);
        }
    }

    /* Warm editorial ivory base with multi-layered dot-matrix + diagonal weave texture */
    [data-testid="stAppViewContainer"] {
        background-color: #F7F5F0;
        background-image:
            radial-gradient(circle at 12% 14%, rgba(67, 56, 202, 0.08) 0%, transparent 38%),
            radial-gradient(circle at 88% 18%, rgba(13, 148, 136, 0.08) 0%, transparent 36%),
            radial-gradient(circle at 75% 88%, rgba(217, 119, 6, 0.06) 0%, transparent 40%),
            radial-gradient(rgba(49, 46, 129, 0.09) 1px, transparent 1px),
            repeating-linear-gradient(
                135deg,
                rgba(67, 56, 202, 0.018) 0px,
                rgba(67, 56, 202, 0.018) 1px,
                transparent 1px,
                transparent 14px
            );
        background-size: 100% 100%, 100% 100%, 100% 100%, 22px 22px, 28px 28px;
        background-attachment: fixed;
    }

    /* Transparent top header blending into textured canvas */
    [data-testid="stHeader"] {
        background: rgba(247, 245, 240, 0.72);
        backdrop-filter: blur(8px);
    }

    /* Smooth entrance animation for page content blocks */
    [data-testid="stMainBlockContainer"] {
        animation: fadeSlideUp 0.42s cubic-bezier(0.22, 1, 0.36, 1);
    }

    /* Deep midnight-indigo textured sidebar */
    [data-testid="stSidebar"] {
        background:
            radial-gradient(circle at 20% 10%, rgba(45, 212, 191, 0.14) 0%, transparent 45%),
            radial-gradient(circle at 85% 85%, rgba(251, 191, 36, 0.10) 0%, transparent 45%),
            linear-gradient(175deg, #1E1B4B 0%, #27235C 52%, #172554 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.12);
    }

    [data-testid="stSidebar"] * {
        color: #EEF2FF;
    }

    [data-testid="stSidebar"] [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 12px;
        padding: 0.6rem 0.75rem;
        backdrop-filter: blur(6px);
    }

    /* Animated sidebar navigation pills with click press & hover slide */
    [data-testid="stSidebar"] [role="radiogroup"] label {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 10px;
        padding: 0.5rem 0.75rem;
        margin-bottom: 0.35rem;
        transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.2s ease,
                    border-color 0.2s ease,
                    box-shadow 0.2s ease;
        cursor: pointer;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: rgba(255, 255, 255, 0.14);
        border-color: rgba(165, 180, 252, 0.45);
        transform: translateX(4px);
    }

    [data-testid="stSidebar"] [role="radiogroup"] label:active {
        transform: scale(0.96) translateX(2px);
        background: rgba(45, 212, 191, 0.22);
    }

    /* Animated aesthetic hero banner */
    .shiksha-banner {
        position: relative;
        overflow: hidden;
        background: linear-gradient(125deg, #1E1B4B 0%, #3730A3 42%, #0F766E 85%, #0D9488 100%);
        background-size: 200% 200%;
        animation: gradientShift 12s ease infinite, fadeSlideUp 0.45s ease-out;
        color: #FFFFFF;
        padding: 1.25rem 1.65rem;
        border-radius: 16px;
        margin-bottom: 1.15rem;
        box-shadow: 0 12px 28px -8px rgba(30, 27, 75, 0.28);
        border: 1px solid rgba(255, 255, 255, 0.18);
    }

    .shiksha-banner::after {
        content: "";
        position: absolute;
        inset: 0;
        background-image: radial-gradient(rgba(255, 255, 255, 0.12) 1px, transparent 1px);
        background-size: 16px 16px;
        pointer-events: none;
        opacity: 0.45;
    }

    .shiksha-banner h1 {
        position: relative;
        margin: 0;
        font-size: 1.88rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #FFFFFF;
    }

    .shiksha-banner p {
        position: relative;
        margin: 0.3rem 0 0 0;
        opacity: 0.92;
        font-size: 0.98rem;
        color: #E0E7FF;
    }

    /* Frosted glass card containers */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(255, 255, 255, 0.78);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(67, 56, 202, 0.13);
        border-radius: 14px !important;
        box-shadow: 0 6px 20px -6px rgba(30, 27, 75, 0.08);
        animation: fadeSlideUp 0.35s ease-out;
        transition: box-shadow 0.25s ease, border-color 0.25s ease;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: rgba(67, 56, 202, 0.24);
        box-shadow: 0 10px 26px -8px rgba(30, 27, 75, 0.12);
    }

    /* Metric cards with pop-in & hover lift */
    [data-testid="stMainBlockContainer"] [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.85);
        border: 1px solid rgba(67, 56, 202, 0.14);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        box-shadow: 0 4px 14px -4px rgba(30, 27, 75, 0.08);
        animation: softPop 0.35s cubic-bezier(0.22, 1, 0.36, 1);
        transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.2s ease,
                    border-color 0.2s ease;
    }

    [data-testid="stMainBlockContainer"] [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: rgba(13, 148, 136, 0.35);
        box-shadow: 0 10px 22px -6px rgba(13, 148, 136, 0.16);
    }

    /* Tactile click ripple + spring press on EVERY button */
    .stButton > button,
    [data-testid="stFormSubmitButton"] > button,
    .stDownloadButton > button {
        position: relative;
        overflow: hidden;
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s ease,
                    background 0.22s ease,
                    border-color 0.22s ease !important;
    }

    .stButton > button::after,
    [data-testid="stFormSubmitButton"] > button::after,
    .stDownloadButton > button::after {
        content: "";
        position: absolute;
        inset: 0;
        background: radial-gradient(circle, rgba(255, 255, 255, 0.45) 10%, transparent 65%);
        transform: scale(0);
        opacity: 0;
        transition: transform 0.45s ease-out, opacity 0.45s ease-out;
        pointer-events: none;
    }

    .stButton > button:active::after,
    [data-testid="stFormSubmitButton"] > button:active::after,
    .stDownloadButton > button:active::after {
        transform: scale(2.6);
        opacity: 0.55;
        transition: 0s;
    }

    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button[kind="primary"] {
        background: linear-gradient(135deg, #4338CA 0%, #0F766E 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        box-shadow: 0 6px 16px -4px rgba(67, 56, 202, 0.38);
    }

    .stButton > button[kind="primary"]:hover,
    [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 22px -4px rgba(15, 118, 110, 0.42);
    }

    .stButton > button[kind="secondary"],
    [data-testid="stFormSubmitButton"] > button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.88) !important;
        border: 1px solid rgba(67, 56, 202, 0.22) !important;
        color: #1E1B4B !important;
    }

    .stButton > button[kind="secondary"]:hover,
    [data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover {
        transform: translateY(-2px);
        border-color: #4338CA !important;
        box-shadow: 0 6px 14px -4px rgba(67, 56, 202, 0.18);
    }

    /* Sidebar secondary buttons (e.g. Sign Out) */
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255, 255, 255, 0.12) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.22) !important;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(255, 255, 255, 0.22) !important;
        border-color: rgba(255, 255, 255, 0.45) !important;
    }

    .stButton > button:active,
    [data-testid="stFormSubmitButton"] > button:active,
    .stDownloadButton > button:active {
        transform: scale(0.95) translateY(0px) !important;
    }

    /* Animated tabs with tactile click */
    [data-baseweb="tab-list"] {
        gap: 0.4rem;
        background: rgba(255, 255, 255, 0.6);
        padding: 0.35rem;
        border-radius: 12px;
        border: 1px solid rgba(67, 56, 202, 0.12);
    }

    [data-baseweb="tab"] {
        border-radius: 8px !important;
        padding: 0.45rem 0.9rem !important;
        transition: transform 0.16s ease, background-color 0.2s ease, color 0.2s ease !important;
    }

    [data-baseweb="tab"]:hover {
        background-color: rgba(67, 56, 202, 0.08) !important;
    }

    [data-baseweb="tab"]:active {
        transform: scale(0.96) !important;
    }

    [data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, rgba(67, 56, 202, 0.14), rgba(13, 148, 136, 0.14)) !important;
        color: #1E1B4B !important;
        font-weight: 700 !important;
    }

    /* File uploader dropzone aesthetic styling */
    [data-testid="stFileUploaderDropzone"] {
        background: rgba(255, 255, 255, 0.72) !important;
        border: 1.5px dashed rgba(67, 56, 202, 0.36) !important;
        border-radius: 12px !important;
        transition: border-color 0.2s ease, transform 0.18s ease, box-shadow 0.2s ease !important;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #0F766E !important;
        box-shadow: 0 6px 18px -6px rgba(15, 118, 110, 0.22);
        transform: translateY(-1px);
    }

    [data-testid="stFileUploaderDropzone"]:active {
        transform: scale(0.985);
    }

    /* Radio options & expanders click animation */
    [data-testid="stMainBlockContainer"] [role="radiogroup"] label {
        background: rgba(255, 255, 255, 0.78);
        border: 1px solid rgba(67, 56, 202, 0.12);
        border-radius: 10px;
        padding: 0.45rem 0.75rem;
        margin-bottom: 0.35rem;
        transition: transform 0.15s ease, border-color 0.2s ease, background-color 0.2s ease;
    }

    [data-testid="stMainBlockContainer"] [role="radiogroup"] label:hover {
        border-color: rgba(67, 56, 202, 0.36);
        background: rgba(238, 242, 255, 0.75);
        transform: translateX(3px);
    }

    [data-testid="stMainBlockContainer"] [role="radiogroup"] label:active {
        transform: scale(0.98);
    }

    /* Alerts & chat messages smooth entrance */
    [data-testid="stAlert"],
    [data-testid="stChatMessage"],
    [data-testid="stExpander"] {
        animation: fadeSlideUp 0.32s cubic-bezier(0.22, 1, 0.36, 1);
        border-radius: 12px !important;
    }
</style>
"""


def inject_aesthetic_theme() -> None:
    """Inject layered textures, aesthetic palette, and click animations."""
    st.markdown(AESTHETIC_THEME_CSS, unsafe_allow_html=True)
