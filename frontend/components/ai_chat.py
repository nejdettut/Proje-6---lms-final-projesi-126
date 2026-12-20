"""Reusable AI Learning Assistant chat component."""

from __future__ import annotations

import streamlit as st

from frontend.components.sidebar import get_api_client
from frontend.services.api_client import APIError


def render_ai_chat(
    *,
    lesson_id: int | None = None,
    lesson_title: str | None = None,
    level: str = "beginner",
    provider: str | None = None,
) -> None:
    """Render an interactive chat interface backed by /api/v1/ai/tutor."""
    if "tutor_messages" not in st.session_state:
        st.session_state["tutor_messages"] = []

    top_col1, top_col2 = st.columns([4, 1])
    with top_col1:
        if lesson_title:
            st.info(f"Aktif ders bağlamı: **{lesson_title}**")
        else:
            st.caption("Genel öğrenme modu (ders seçerek ders odaklı yardım alabilirsiniz).")
    with top_col2:
        if st.button("Sohbeti Temizle", use_container_width=True):
            st.session_state["tutor_messages"] = []
            st.rerun()

    for msg in st.session_state["tutor_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                st.caption(msg["meta"])

    prompt = st.chat_input("Dersle veya konuyla ilgili sorunuzu yazın...")
    if prompt:
        st.session_state["tutor_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("AI Öğrenme Asistanı yanıt hazırlıyor..."):
                try:
                    payload = {
                        "question": prompt,
                        "lesson_id": lesson_id,
                        "level": level,
                        "language": "tr",
                    }
                    if provider:
                        payload["provider"] = provider
                    res = get_api_client().ai_tutor(payload)
                    answer = res["answer"]
                    meta = f"Sağlayıcı: {res['provider']} ({res['model_name']}) • {res['disclaimer']}"
                    st.markdown(answer)
                    st.caption(meta)
                    st.session_state["tutor_messages"].append(
                        {"role": "assistant", "content": answer, "meta": meta}
                    )
                except APIError as exc:
                    st.error(exc.message)
