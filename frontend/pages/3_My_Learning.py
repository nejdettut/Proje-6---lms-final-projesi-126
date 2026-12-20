"""My Learning page: enrolled courses, lesson viewer, completion tracking, and AI summary."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
client = get_api_client()

render_page_header(
    "Öğrenimim",
    "Kayıtlı kurslarınızı takip edin, dersleri tamamlayın ve AI ders özeti oluşturun",
)

try:
    enrollments = client.my_enrollments()
except APIError as exc:
    st.error(exc.message)
    st.stop()

if not enrollments:
    st.info("Henüz kayıtlı olduğunuz bir kurs yok. Kurs Kataloğu'ndan bir kursa kaydolun.")
    st.stop()

course_options = {e["course_id"]: f"{e['course_title']} (%{e['progress_percentage']:.0f})" for e in enrollments}
default_cid = st.session_state.get("selected_course_id")
course_ids = list(course_options.keys())
default_idx = course_ids.index(default_cid) if default_cid in course_ids else 0

selected_course_id = st.selectbox(
    "Aktif Kurs Seçin",
    options=course_ids,
    index=default_idx,
    format_func=lambda cid: course_options[cid],
)
st.session_state["selected_course_id"] = selected_course_id

try:
    lessons = client.list_lessons(selected_course_id)
    progress = client.course_progress(selected_course_id)
except APIError as exc:
    st.error(exc.message)
    st.stop()

completed_ids = set(progress.get("completed_lesson_ids", []))
st.progress(
    min(max(progress["progress_percentage"] / 100.0, 0.0), 1.0),
    text=f"Kurs İlerlemesi: {progress['completed_lessons']} / {progress['total_published_lessons']} ders (%{progress['progress_percentage']:.0f})",
)

if not lessons:
    st.info("Bu kursta henüz yayınlanmış ders bulunmuyor.")
    st.stop()

col_list, col_content = st.columns([1.2, 2.8])

with col_list:
    st.markdown("### Ders Listesi")
    lesson_ids = [item["id"] for item in lessons]
    saved_lid = st.session_state.get("selected_lesson_id")
    lesson_idx = lesson_ids.index(saved_lid) if saved_lid in lesson_ids else 0

    selected_lesson_id = st.radio(
        "Dersler",
        options=lesson_ids,
        index=lesson_idx,
        format_func=lambda lid: next(
            (
                f"{'✅' if l['id'] in completed_ids else '⬜'} {l['position']}. {l['title']}"
                for l in lessons
                if l["id"] == lid
            ),
            str(lid),
        ),
        label_visibility="collapsed",
    )
    st.session_state["selected_lesson_id"] = selected_lesson_id

with col_content:
    try:
        lesson = client.get_lesson(selected_lesson_id)
    except APIError as exc:
        st.error(exc.message)
        st.stop()

    st.subheader(lesson["title"])
    if lesson.get("video_url"):
        st.markdown(f"🎬 **Video Kaynağı:** {lesson['video_url']}")
    if lesson.get("document_url"):
        st.markdown(f"📄 **Doküman Kaynağı:** {lesson['document_url']}")

    with st.container(border=True):
        st.markdown(lesson["content"] or "_Bu ders için henüz metin içeriği eklenmemiş._")

    act1, act2, act3, act4 = st.columns(4)
    is_done = lesson["id"] in completed_ids

    with act1:
        if st.button(
            "Tamamlandı ✓" if is_done else "Dersi Tamamla",
            type="primary" if not is_done else "secondary",
            use_container_width=True,
            disabled=is_done,
        ):
            try:
                client.complete_lesson(lesson["id"])
                st.success("Ders tamamlandı olarak işaretlendi!")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)

    with act2:
        if st.button("AI ile Özetle", use_container_width=True):
            with st.spinner("AI ders özeti oluşturuluyor..."):
                try:
                    res = client.ai_summarize(
                        {
                            "lesson_id": lesson["id"],
                            "length": "medium",
                            "level": "beginner",
                            "language": "tr",
                        }
                    )
                    st.session_state["last_lesson_summary"] = res
                except APIError as exc:
                    st.error(exc.message)

    with act3:
        if st.button("AI Asistana Sor", use_container_width=True):
            st.session_state["selected_lesson_id"] = lesson["id"]
            st.switch_page("frontend/pages/4_AI_Assistant.py")

    with act4:
        curr_pos_idx = lesson_ids.index(lesson["id"])
        has_next = curr_pos_idx + 1 < len(lesson_ids)
        if st.button("Sonraki Ders →", use_container_width=True, disabled=not has_next):
            st.session_state["selected_lesson_id"] = lesson_ids[curr_pos_idx + 1]
            st.rerun()

    if st.session_state.get("last_lesson_summary"):
        summary_res = st.session_state["last_lesson_summary"]
        sdata = summary_res["summary"]
        st.markdown("---")
        st.markdown("### AI Ders Özeti")
        st.info(sdata["short_summary"])
        c_s1, c_s2 = st.columns(2)
        with c_s1:
            st.markdown("**Anahtar Kavramlar**")
            for item in sdata.get("key_concepts", []):
                st.markdown(f"- {item}")
        with c_s2:
            st.markdown("**Öğrenme Kazanımları**")
            for item in sdata.get("learning_outcomes", []):
                st.markdown(f"- {item}")
        if sdata.get("important_points"):
            st.markdown("**Önemli Bilgiler**")
            for item in sdata["important_points"]:
                st.markdown(f"- {item}")
        st.caption(
            f"Sağlayıcı: {summary_res['provider']} ({summary_res['model_name']}) • {summary_res['disclaimer']}"
        )
