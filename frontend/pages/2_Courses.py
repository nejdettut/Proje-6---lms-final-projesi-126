"""Course catalog page with search, category/level filters, and enrollment."""

from __future__ import annotations

import streamlit as st

from frontend.components.course_card import render_course_card
from frontend.components.navbar import render_page_header
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
client = get_api_client()

render_page_header(
    "Kurs Kataloğu",
    "Yayınlanmış kursları keşfedin, filtreleyin ve tek tıkla kayıt olun",
)

col_s1, col_s2, col_s3 = st.columns([3, 2, 2])
with col_s1:
    query = st.text_input("Kurs Ara", placeholder="Python, FastAPI, Yapay Zeka...")
with col_s2:
    level_filter = st.selectbox(
        "Seviye",
        ["Tümü", "beginner", "intermediate", "advanced"],
        format_func=lambda x: {
            "Tümü": "Tüm Seviyeler",
            "beginner": "Başlangıç",
            "intermediate": "Orta",
            "advanced": "İleri",
        }.get(x, x),
    )
with col_s3:
    category_filter = st.text_input("Kategori (opsiyonel)", placeholder="Yazılım Geliştirme")

try:
    courses = client.list_courses(
        q=query or None,
        category=category_filter or None,
        level=level_filter if level_filter != "Tümü" else None,
    )
    my_enr = client.my_enrollments()
    enrolled_map = {e["course_id"]: e for e in my_enr}
except APIError as exc:
    st.error(exc.message)
    st.stop()

if not courses:
    st.info("Filtrelere uygun yayınlanmış kurs bulunamadı.")
else:
    cols = st.columns(2)
    for idx, course in enumerate(courses):
        enr = enrolled_map.get(course["id"])
        with cols[idx % 2]:
            action = render_course_card(
                course,
                enrolled=enr is not None,
                progress_pct=enr["progress_percentage"] if enr else None,
                key_prefix="catalog",
            )
            if action == "enroll":
                try:
                    client.enroll(course["id"])
                    st.success(f"'{course['title']}' kursuna başarıyla kaydoldunuz!")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)
            elif action == "open":
                st.session_state["selected_course_id"] = course["id"]
                st.switch_page("frontend/pages/3_My_Learning.py")
            elif action == "detail":
                st.session_state["detail_course_id"] = course["id"]

if st.session_state.get("detail_course_id"):
    cid = st.session_state["detail_course_id"]
    st.divider()
    try:
        detail = client.get_course(cid)
        lessons = client.list_lessons(cid)
        st.subheader(f"Kurs Detayı: {detail['title']}")
        st.write(detail["description"])
        st.markdown("**Ders Müfredatı:**")
        if not lessons:
            st.caption("Bu kursa henüz ders eklenmemiş.")
        else:
            for lesson in lessons:
                st.markdown(f"- **{lesson['position']}. {lesson['title']}**")
    except APIError as exc:
        st.error(exc.message)
