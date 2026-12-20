"""Top page header/navbar component."""

from __future__ import annotations

import streamlit as st


def render_page_header(title: str, subtitle: str = "") -> None:
    """Render a consistent branded page header banner."""
    subtitle_html = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"""
        <div class="lms-header">
            <h1>{title}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
