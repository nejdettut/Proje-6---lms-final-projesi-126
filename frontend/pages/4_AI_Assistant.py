"""AI Learning Assistant & Open-Ended Answer Analysis page."""

from __future__ import annotations

import streamlit as st

from frontend.components.ai_chat import render_ai_chat
from frontend.components.navbar import render_page_header
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
client = get_api_client()

render_page_header(
    "AI Öğrenme Asistanı",
    "Ders odaklı soru-cevap, konu açıklaması ve açık uçlu cevap analizi",
)

tab_chat, tab_analyze = st.tabs(["AI Tutor Sohbet", "Açık Uçlu Cevap Analizi"])

with tab_chat:
    lesson_choices: list[tuple[int | None, str]] = [(None, "Genel Mod (Ders Seçmeden)")]
    try:
        enrollments = client.my_enrollments()
        for enr in enrollments:
            lessons = client.list_lessons(enr["course_id"])
            for l in lessons:
                lesson_choices.append((l["id"], f"{enr['course_title']} → {l['title']}"))
    except APIError:
        pass

    col_opt1, col_opt2, col_opt3 = st.columns([3, 1.5, 1.5])
    with col_opt1:
        ids = [item[0] for item in lesson_choices]
        labels = {item[0]: item[1] for item in lesson_choices}
        saved_lid = st.session_state.get("selected_lesson_id")
        default_idx = ids.index(saved_lid) if saved_lid in ids else 0
        chosen_lid = st.selectbox(
            "Ders Bağlamı",
            options=ids,
            index=default_idx,
            format_func=lambda x: labels[x],
        )
    with col_opt2:
        level = st.selectbox(
            "Açıklama Seviyesi",
            ["beginner", "intermediate", "advanced"],
            format_func=lambda x: {"beginner": "Başlangıç", "intermediate": "Orta", "advanced": "İleri"}[x],
        )
    with col_opt3:
        provider_opt = st.selectbox("AI Sağlayıcı", ["Varsayılan", "gemini", "groq"])

    render_ai_chat(
        lesson_id=chosen_lid,
        lesson_title=labels[chosen_lid] if chosen_lid else None,
        level=level,
        provider=None if provider_opt == "Varsayılan" else provider_opt,
    )

with tab_analyze:
    st.markdown("Açık uçlu bir soruya verdiğiniz cevabı yapay zeka ile analiz edin.")
    with st.form("analyze_answer_form"):
        question = st.text_area("Soru", placeholder="Python'da for ve while döngüleri arasındaki temel fark nedir?")
        ref_answer = st.text_area(
            "Referans Cevap",
            placeholder="For döngüsü koleksiyonlar üzerinde yineleme yapar; while döngüsü bir koşul doğru olduğu sürece çalışır.",
        )
        student_answer = st.text_area("Öğrenci Cevabı", placeholder="Cevabınızı buraya yazın...")
        criteria = st.text_input("Değerlendirme Kriterleri (opsiyonel)", placeholder="Kavram doğruluğu, açıklık, örnek")
        submitted = st.form_submit_button("Cevabı Analiz Et", type="primary")

    if submitted:
        if not question.strip() or not ref_answer.strip() or not student_answer.strip():
            st.error("Soru, referans cevap ve öğrenci cevabı alanları zorunludur.")
        else:
            with st.spinner("AI cevabı değerlendiriyor..."):
                try:
                    res = client.ai_analyze_answer(
                        {
                            "question": question,
                            "reference_answer": ref_answer,
                            "student_answer": student_answer,
                            "criteria": criteria,
                            "language": "tr",
                        }
                    )
                    analysis = res["analysis"]
                    st.metric("Önerilen Puan", f"{analysis['score']} / 100")
                    st.info(analysis["feedback"])
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown("**Güçlü Yönler**")
                        for s in analysis.get("strengths", []):
                            st.markdown(f"- ✅ {s}")
                    with c2:
                        st.markdown("**Gelişim Önerileri**")
                        for imp in analysis.get("improvements", []):
                            st.markdown(f"- 💡 {imp}")
                    st.caption(f"Sağlayıcı: {res['provider']} ({res['model_name']}) • {res['disclaimer']}")
                except APIError as exc:
                    st.error(exc.message)
