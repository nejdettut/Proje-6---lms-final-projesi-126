"""Quizzes page: take course quizzes and view personal quiz attempt history."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.quiz_component import render_quiz_form, render_quiz_result
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
client = get_api_client()

render_page_header(
    "Quizler ve Değerlendirme",
    "Kayıtlı kurslarınızdaki quizleri çözün ve geçmiş puanlarınızı inceleyin",
)

tab_take, tab_history = st.tabs(["Quiz Çöz", "Quiz Geçmişim"])

with tab_take:
    try:
        enrollments = client.my_enrollments()
    except APIError as exc:
        st.error(exc.message)
        enrollments = []

    if not enrollments:
        st.info("Quiz çözmek için önce bir kursa kayıt olmalısınız.")
    else:
        course_map = {e["course_id"]: e["course_title"] for e in enrollments}
        selected_cid = st.selectbox(
            "Kurs Seçin",
            options=list(course_map.keys()),
            format_func=lambda cid: course_map[cid],
        )

        try:
            quizzes = client.list_course_quizzes(selected_cid)
        except APIError as exc:
            st.error(exc.message)
            quizzes = []

        if not quizzes:
            st.info("Bu kurs için henüz quiz eklenmemiş.")
        else:
            quiz_map = {
                q["id"]: f"{q['title']} ({q['question_count']} soru){' • 🤖 AI' if q['is_ai_generated'] else ''}"
                for q in quizzes
            }
            selected_qid = st.selectbox(
                "Quiz Seçin",
                options=list(quiz_map.keys()),
                format_func=lambda qid: quiz_map[qid],
            )
            try:
                quiz_detail = client.get_quiz(selected_qid)
                submitted_answers = render_quiz_form(quiz_detail)
                if submitted_answers is not None:
                    with st.spinner("Cevaplarınız değerlendiriliyor..."):
                        attempt = client.submit_quiz(selected_qid, submitted_answers)
                        st.session_state["latest_quiz_attempt"] = attempt
            except APIError as exc:
                st.error(exc.message)

            if st.session_state.get("latest_quiz_attempt"):
                st.markdown("---")
                render_quiz_result(st.session_state["latest_quiz_attempt"])

with tab_history:
    try:
        attempts = client.my_quiz_attempts()
    except APIError as exc:
        st.error(exc.message)
        attempts = []

    if not attempts:
        st.info("Henüz tamamlanmış bir quiz denemeniz bulunmuyor.")
    else:
        df = pd.DataFrame(
            [
                {
                    "Quiz": a["quiz_title"],
                    "Puan": f"{a['score']} / {a['max_score']}",
                    "Başarı (%)": a["percentage"],
                    "Tarih": a.get("completed_at") or a.get("started_at"),
                }
                for a in attempts
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        selected_att_id = st.selectbox(
            "Detayını incelemek istediğiniz denemeyi seçin",
            options=[a["id"] for a in attempts],
            format_func=lambda aid: next(
                (f"#{a['id']} - {a['quiz_title']} (%{a['percentage']:.0f})" for a in attempts if a["id"] == aid),
                str(aid),
            ),
        )
        chosen = next((a for a in attempts if a["id"] == selected_att_id), None)
        if chosen:
            render_quiz_result(chosen)
