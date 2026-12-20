"""Reusable course card component."""

from __future__ import annotations

from typing import Any

import streamlit as st


def render_course_card(
    course: dict[str, Any],
    *,
    enrolled: bool = False,
    progress_pct: float | None = None,
    key_prefix: str = "course",
) -> str | None:
    """Render a course summary card and return clicked action ('enroll' | 'open' | None)."""
    level_map = {
        "beginner": "Başlangıç",
        "intermediate": "Orta",
        "advanced": "İleri",
    }
    status_map = {
        "published": ("Yayında", "lms-badge-success"),
        "draft": ("Taslak", "lms-badge-warning"),
        "archived": ("Arşivlendi", "lms-badge-muted"),
    }
    status_label, status_cls = status_map.get(
        course.get("status", "draft"), (course.get("status", ""), "lms-badge-muted")
    )

    action: str | None = None
    with st.container(border=True):
        if course.get("thumbnail_url"):
            st.image(course["thumbnail_url"], use_container_width=True)

        st.markdown(
            f"""
            <div style="margin-bottom: 0.4rem;">
                <span class="lms-badge lms-badge-primary">{course.get('category', 'Genel')}</span>
                <span class="lms-badge lms-badge-accent">{level_map.get(course.get('level', ''), course.get('level', ''))}</span>
                <span class="lms-badge {status_cls}">{status_label}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.subheader(course.get("title", "İsimsiz Kurs"))
        desc = course.get("description", "")
        st.write(desc[:180] + ("..." if len(desc) > 180 else ""))

        col_meta1, col_meta2 = st.columns(2)
        with col_meta1:
            st.caption(f"Eğitmen: **{course.get('instructor_name') or 'Belirtilmedi'}**")
        with col_meta2:
            st.caption(
                f"Ders: **{course.get('published_lesson_count', course.get('lesson_count', 0))}** | "
                f"Öğrenci: **{course.get('enrollment_count', 0)}**"
            )

        if progress_pct is not None:
            st.progress(min(max(progress_pct / 100.0, 0.0), 1.0), text=f"İlerleme: %{progress_pct:.0f}")

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if enrolled:
                if st.button("Kursa Devam Et", key=f"{key_prefix}_open_{course['id']}", use_container_width=True, type="primary"):
                    action = "open"
            elif course.get("status") == "published":
                if st.button("Kursa Kaydol", key=f"{key_prefix}_enroll_{course['id']}", use_container_width=True, type="primary"):
                    action = "enroll"
        with btn_col2:
            if st.button("Detaylar", key=f"{key_prefix}_detail_{course['id']}", use_container_width=True):
                action = "detail"

    return action
