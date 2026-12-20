"""Design system and CSS theming aligned with LMS_AI_MASTER_PLAN.md Section 11.2."""

from __future__ import annotations

import streamlit as st

COLORS = {
    "primary": "#2563EB",
    "secondary": "#0F172A",
    "accent": "#14B8A6",
    "background": "#F8FAFC",
    "surface": "#FFFFFF",
    "text": "#0F172A",
    "muted_text": "#64748B",
    "success": "#16A34A",
    "warning": "#F59E0B",
    "error": "#DC2626",
}


def apply_custom_theme() -> None:
    """Inject modern educational SaaS styling into the active Streamlit page."""
    st.markdown(
        f"""
        <style>
        .lms-header {{
            background: linear-gradient(135deg, {COLORS['secondary']} 0%, {COLORS['primary']} 100%);
            color: white;
            padding: 1.4rem 1.8rem;
            border-radius: 14px;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
        }}
        .lms-header h1 {{
            margin: 0;
            font-size: 1.65rem;
            font-weight: 700;
            color: white;
        }}
        .lms-header p {{
            margin: 0.35rem 0 0 0;
            color: #E2E8F0;
            font-size: 0.95rem;
        }}
        .lms-card {{
            background: {COLORS['surface']};
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.15rem 1.25rem;
            margin-bottom: 1rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
        }}
        .lms-badge {{
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            margin-right: 0.35rem;
        }}
        .lms-badge-primary {{ background: #DBEAFE; color: #1D4ED8; }}
        .lms-badge-accent {{ background: #CCFBF1; color: #0F766E; }}
        .lms-badge-success {{ background: #DCFCE7; color: #15803D; }}
        .lms-badge-warning {{ background: #FEF3C7; color: #B45309; }}
        .lms-badge-muted {{ background: #F1F5F9; color: #475569; }}
        .lms-metric-card {{
            background: {COLORS['surface']};
            border: 1px solid #E2E8F0;
            border-left: 4px solid {COLORS['primary']};
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }}
        .lms-metric-label {{
            color: {COLORS['muted_text']};
            font-size: 0.82rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }}
        .lms-metric-value {{
            color: {COLORS['text']};
            font-size: 1.65rem;
            font-weight: 700;
            margin-top: 0.2rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
