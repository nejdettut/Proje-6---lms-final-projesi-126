"""Instructor Panel: manage courses, lessons, AI quiz generation, and enrolled students."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
if user.get("role") not in ("instructor", "admin"):
    st.error("Bu sayfaya erişim için Eğitmen veya Yönetici yetkisi gereklidir.")
    st.stop()

client = get_api_client()

render_page_header(
    "Eğitmen Paneli",
    "Kurs oluşturun, ders ekleyin, AI ile quiz hazırlayın ve öğrenci ilerlemesini izleyin",
)

tab_courses, tab_lessons, tab_ai_quiz, tab_students = st.tabs(
    ["Kurs Yönetimi", "Ders Yönetimi", "AI Quiz Üretici", "Kayıtlı Öğrenciler"]
)

try:
    my_courses = client.list_my_courses()
except APIError as exc:
    st.error(exc.message)
    my_courses = []

with tab_courses:
    st.subheader("Yeni Kurs Oluştur")
    with st.form("create_course_form"):
        c_title = st.text_input("Kurs Başlığı", placeholder="Veri Bilimine Giriş")
        c_desc = st.text_area("Açıklama", placeholder="Kursun kapsamı ve hedefleri...")
        col1, col2, col3 = st.columns(3)
        with col1:
            c_cat = st.text_input("Kategori", value="Yazılım Geliştirme")
        with col2:
            c_level = st.selectbox("Seviye", ["beginner", "intermediate", "advanced"])
        with col3:
            c_status = st.selectbox("Yayın Durumu", ["draft", "published"])
        c_thumb = st.text_input("Kapak Görseli URL (opsiyonel)")
        if st.form_submit_button("Kursu Oluştur", type="primary"):
            if not c_title.strip():
                st.error("Kurs başlığı zorunludur.")
            else:
                try:
                    client.create_course(
                        {
                            "title": c_title,
                            "description": c_desc,
                            "category": c_cat,
                            "level": c_level,
                            "status": c_status,
                            "thumbnail_url": c_thumb or None,
                        }
                    )
                    st.success("Kurs başarıyla oluşturuldu!")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)

    st.divider()
    st.subheader("Mevcut Kurslarım")
    if not my_courses:
        st.info("Henüz oluşturduğunuz bir kurs yok.")
    else:
        for course in my_courses:
            with st.expander(f"{course['title']} [{course['status'].upper()}] — {course['lesson_count']} ders"):
                with st.form(f"edit_course_{course['id']}"):
                    e_title = st.text_input("Başlık", value=course["title"])
                    e_desc = st.text_area("Açıklama", value=course["description"])
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        e_cat = st.text_input("Kategori", value=course["category"])
                    with ec2:
                        levels = ["beginner", "intermediate", "advanced"]
                        e_level = st.selectbox("Seviye", levels, index=levels.index(course["level"]) if course["level"] in levels else 0)
                    with ec3:
                        statuses = ["draft", "published", "archived"]
                        e_status = st.selectbox("Durum", statuses, index=statuses.index(course["status"]) if course["status"] in statuses else 0)
                    b1, b2 = st.columns(2)
                    with b1:
                        save_btn = st.form_submit_button("Değişiklikleri Kaydet", type="primary", use_container_width=True)
                    with b2:
                        arch_btn = st.form_submit_button("Kursu Arşivle", use_container_width=True)

                    if save_btn:
                        try:
                            client.update_course(
                                course["id"],
                                {
                                    "title": e_title,
                                    "description": e_desc,
                                    "category": e_cat,
                                    "level": e_level,
                                    "status": e_status,
                                },
                            )
                            st.success("Kurs güncellendi!")
                            st.rerun()
                        except APIError as exc:
                            st.error(exc.message)
                    if arch_btn:
                        try:
                            client.archive_course(course["id"])
                            st.warning("Kurs arşivlendi ve yeni kayıtlara kapatıldı.")
                            st.rerun()
                        except APIError as exc:
                            st.error(exc.message)

with tab_lessons:
    if not my_courses:
        st.info("Ders eklemek için önce bir kurs oluşturun.")
    else:
        cmap = {c["id"]: c["title"] for c in my_courses}
        sel_cid = st.selectbox("Kurs Seçin", list(cmap.keys()), format_func=lambda x: cmap[x], key="lesson_mgmt_cid")

        with st.form("add_lesson_form"):
            st.markdown("#### Yeni Ders Ekle")
            l_title = st.text_input("Ders Başlığı")
            l_content = st.text_area("Ders İçeriği (Markdown destekli)", height=180)
            lc1, lc2, lc3 = st.columns(3)
            with lc1:
                l_video = st.text_input("Video URL (opsiyonel)")
            with lc2:
                l_doc = st.text_input("Doküman URL (opsiyonel)")
            with lc3:
                l_pub = st.checkbox("Yayınla", value=True)
            if st.form_submit_button("Dersi Ekle", type="primary"):
                if not l_title.strip():
                    st.error("Ders başlığı zorunludur.")
                else:
                    try:
                        client.create_lesson(
                            sel_cid,
                            {
                                "title": l_title,
                                "content": l_content,
                                "video_url": l_video or None,
                                "document_url": l_doc or None,
                                "is_published": l_pub,
                            },
                        )
                        st.success("Ders eklendi!")
                        st.rerun()
                    except APIError as exc:
                        st.error(exc.message)

        st.divider()
        try:
            lessons = client.list_lessons(sel_cid)
            for item in lessons:
                c1, c2 = st.columns([5, 1])
                with c1:
                    st.markdown(f"**{item['position']}. {item['title']}** {'(Yayında)' if item['is_published'] else '(Taslak)'}")
                with c2:
                    if st.button("Sil", key=f"del_lesson_{item['id']}"):
                        try:
                            client.delete_lesson(item["id"])
                            st.rerun()
                        except APIError as exc:
                            st.error(exc.message)
        except APIError as exc:
            st.error(exc.message)

with tab_ai_quiz:
    if not my_courses:
        st.info("AI ile quiz üretmek için önce bir kurs ve ders oluşturun.")
    else:
        cmap = {c["id"]: c["title"] for c in my_courses}
        q_cid = st.selectbox("Kurs Seçin", list(cmap.keys()), format_func=lambda x: cmap[x], key="ai_quiz_cid")
        try:
            q_lessons = client.list_lessons(q_cid)
        except APIError:
            q_lessons = []

        lmap = {l["id"]: f"{l['position']}. {l['title']}" for l in q_lessons}
        q_lid = st.selectbox("Kaynak Ders", list(lmap.keys()), format_func=lambda x: lmap[x]) if lmap else None

        col_q1, col_q2 = st.columns(2)
        with col_q1:
            num_q = st.slider("Soru Sayısı", min_value=1, max_value=10, value=3)
        with col_q2:
            diff = st.selectbox("Zorluk", ["easy", "medium", "hard"], index=1)

        if st.button("AI ile Quiz Soruları Üret", type="primary", disabled=q_lid is None):
            with st.spinner("AI çoktan seçmeli sorular üretiyor..."):
                try:
                    res = client.ai_generate_quiz(
                        {
                            "lesson_id": q_lid,
                            "num_questions": num_q,
                            "difficulty": diff,
                            "language": "tr",
                        }
                    )
                    st.session_state["ai_generated_quiz"] = {
                        "course_id": q_cid,
                        "lesson_id": q_lid,
                        "questions": res["questions"],
                        "meta": f"{res['provider']} ({res['model_name']})",
                    }
                    st.info(res["note"])
                except APIError as exc:
                    st.error(exc.message)

        draft = st.session_state.get("ai_generated_quiz")
        if draft and draft.get("questions"):
            st.markdown("### Üretilen Soruları İncele ve Kaydet")
            st.caption(f"Üretici: {draft['meta']}")
            quiz_title = st.text_input("Quiz Başlığı", value="AI Destekli Değerlendirme Quizi")
            for idx, q in enumerate(draft["questions"], start=1):
                with st.container(border=True):
                    st.markdown(f"**{idx}. {q['question']}**")
                    for oi, opt in enumerate(q["options"]):
                        mark = "✅" if oi == q["correct_answer"] else "•"
                        st.write(f"  {mark} {chr(65 + oi)}) {opt}")
                    if q.get("explanation"):
                        st.caption(f"Açıklama: {q['explanation']}")

            if st.button("Onayla ve Quizi Kaydet", type="primary"):
                try:
                    payload = {
                        "course_id": draft["course_id"],
                        "lesson_id": draft["lesson_id"],
                        "title": quiz_title,
                        "is_ai_generated": True,
                        "questions": [
                            {
                                "question_text": q["question"],
                                "question_type": "multiple_choice",
                                "options": q["options"],
                                "correct_answer": q["correct_answer"],
                                "explanation": q.get("explanation", ""),
                                "points": 10.0,
                            }
                            for q in draft["questions"]
                        ],
                    }
                    client.create_quiz(payload)
                    st.session_state.pop("ai_generated_quiz", None)
                    st.success("Quiz başarıyla veritabanına kaydedildi!")
                except APIError as exc:
                    st.error(exc.message)

with tab_students:
    if not my_courses:
        st.info("Kayıtlı öğrencileri görmek için önce kurs oluşturun.")
    else:
        cmap = {c["id"]: c["title"] for c in my_courses}
        st_cid = st.selectbox("Kurs Seçin", list(cmap.keys()), format_func=lambda x: cmap[x], key="students_cid")
        try:
            enr_list = client.course_enrollments(st_cid)
            if not enr_list:
                st.info("Bu kursa henüz kayıtlı öğrenci bulunmuyor.")
            else:
                df = pd.DataFrame(
                    [
                        {
                            "Öğrenci": e["user_name"],
                            "E-posta": e["user_email"],
                            "Tamamlanan Ders": f"{e['completed_lessons']} / {e['total_published_lessons']}",
                            "İlerleme (%)": e["progress_percentage"],
                            "Kayıt Tarihi": e["enrolled_at"],
                        }
                        for e in enr_list
                    ]
                )
                st.dataframe(df, use_container_width=True, hide_index=True)
        except APIError as exc:
            st.error(exc.message)
