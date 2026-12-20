"""Role-aware Dashboard page (Student, Instructor, Admin)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.progress_card import render_metric_card, render_progress_card
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
client = get_api_client()
role = user.get("role", "student")

render_page_header(
    f"Hoş geldiniz, {user['full_name']}",
    "Kişisel öğrenme, eğitmen veya sistem yönetimi özetiniz",
)

try:
    if role == "admin":
        stats = client.system_analytics()
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("Toplam Kullanıcı", stats["users"]["total"], "#2563EB")
        with c2:
            render_metric_card("Toplam Kurs", stats["courses"]["total"], "#14B8A6")
        with c3:
            render_metric_card("Toplam Kayıt", stats["learning"]["total_enrollments"], "#16A34A")
        with c4:
            render_metric_card("AI İstek Sayısı", stats["ai"]["total_requests"], "#F59E0B")

        st.markdown("### Platform Dağılımı")
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            by_role = stats["users"]["by_role"]
            if by_role:
                df_role = pd.DataFrame(
                    [{"Rol": k, "Kullanıcı": v} for k, v in by_role.items()]
                )
                fig = px.pie(df_role, names="Rol", values="Kullanıcı", title="Rol Bazlı Kullanıcı Dağılımı")
                st.plotly_chart(fig, use_container_width=True)
        with col_g2:
            by_feat = stats["ai"]["by_feature"]
            if by_feat:
                df_ai = pd.DataFrame(
                    [{"Özellik": k, "İstek": v} for k, v in by_feat.items()]
                )
                fig2 = px.bar(df_ai, x="Özellik", y="İstek", title="AI Özellik Kullanımı")
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("Henüz kaydedilmiş AI isteği bulunmuyor.")

    elif role == "instructor":
        stats = client.instructor_analytics()
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("Toplam Kurs", stats["total_courses"], "#2563EB")
        with c2:
            render_metric_card("Yayındaki Kurslar", stats["published_courses"], "#16A34A")
        with c3:
            render_metric_card("Toplam Öğrenci Kaydı", stats["total_enrollments"], "#14B8A6")
        with c4:
            render_metric_card("Oluşturulan Quizler", stats["total_quizzes"], "#F59E0B")

        st.markdown("### Kurslarım")
        my_courses = client.list_my_courses()
        if not my_courses:
            st.info("Henüz bir kurs oluşturmadınız. Eğitmen Paneli'nden ilk kursunuzu oluşturabilirsiniz.")
        else:
            df = pd.DataFrame(
                [
                    {
                        "Kurs": c["title"],
                        "Kategori": c["category"],
                        "Durum": c["status"],
                        "Ders": c["lesson_count"],
                        "Öğrenci": c["enrollment_count"],
                    }
                    for c in my_courses
                ]
            )
            st.dataframe(df, use_container_width=True, hide_index=True)

    else:
        summary = client.my_progress()
        avg_q = f"%{summary['average_quiz_score']:.0f}" if summary["average_quiz_score"] is not None else "-"
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("Kayıtlı Kurslar", summary["enrolled_courses_count"], "#2563EB")
        with c2:
            render_metric_card("Tamamlanan Dersler", summary["completed_lessons_total"], "#16A34A")
        with c3:
            render_metric_card("Ortalama Quiz Puanı", avg_q, "#F59E0B")
        with c4:
            render_metric_card("Genel İlerleme", f"%{summary['overall_progress_percentage']:.0f}", "#14B8A6")

        st.markdown("### Öğrenmeye Devam Et")
        if not summary["courses"]:
            st.info("Henüz bir kursa kayıtlı değilsiniz. Kurs Kataloğu sayfasından kursları keşfedin!")
        else:
            for item in summary["courses"]:
                render_progress_card(
                    item["course_title"],
                    item["completed_lessons"],
                    item["total_published_lessons"],
                    item["progress_percentage"],
                )

            df_prog = pd.DataFrame(
                [
                    {"Kurs": c["course_title"], "İlerleme (%)": c["progress_percentage"]}
                    for c in summary["courses"]
                ]
            )
            fig = px.bar(
                df_prog,
                x="Kurs",
                y="İlerleme (%)",
                range_y=[0, 100],
                title="Kurs Bazlı Öğrenme İlerlemesi",
            )
            st.plotly_chart(fig, use_container_width=True)

except APIError as exc:
    st.error(exc.message)
