"""Metric and learning progress card components."""

from __future__ import annotations

import streamlit as st


def render_metric_card(label: str, value: str | int | float, accent_color: str = "#2563EB") -> None:
    """Render a styled KPI metric card."""
    st.markdown(
        f"""
        <div class="lms-metric-card" style="border-left-color: {accent_color};">
            <div class="lms-metric-label">{label}</div>
            <div class="lms-metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_progress_card(
    course_title: str,
    completed: int,
    total: int,
    percentage: float,
) -> None:
    """Render a course learning progress bar card."""
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        with c1:
            st.markdown(f"**{course_title}**")
            st.caption(f"{completed} / {total} ders tamamlandı")
        with c2:
            st.markdown(f"<div style='text-align:right;font-weight:700;color:#2563EB;'>%{percentage:.0f}</div>", unsafe_allow_html=True)
        st.progress(min(max(percentage / 100.0, 0.0), 1.0))
