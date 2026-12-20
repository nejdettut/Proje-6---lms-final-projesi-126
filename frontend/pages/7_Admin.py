"""Admin Panel: user role management, course moderation, and AI usage monitoring."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
if user.get("role") != "admin":
    st.error("Bu sayfaya yalnızca Yönetici (Admin) erişebilir.")
    st.stop()

client = get_api_client()

render_page_header(
    "Yönetici Paneli",
    "Kullanıcı rolleri, kurs denetimi ve yapay zeka kullanım istatistikleri",
)

tab_users, tab_courses, tab_ai = st.tabs(["Kullanıcı Yönetimi", "Tüm Kurslar", "AI Kullanım Kayıtları"])

with tab_users:
    try:
        users = client.list_users()
    except APIError as exc:
        st.error(exc.message)
        users = []

    if users:
        df = pd.DataFrame(
            [
                {
                    "ID": u["id"],
                    "Ad Soyad": u["full_name"],
                    "E-posta": u["email"],
                    "Rol": u["role"],
                    "Aktif": "Evet" if u["is_active"] else "Hayır",
                }
                for u in users
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.subheader("Kullanıcı Rolü / Durumu Güncelle")
        umap = {u["id"]: f"#{u['id']} - {u['full_name']} ({u['email']}) [{u['role']}]" for u in users}
        sel_uid = st.selectbox("Kullanıcı Seçin", list(umap.keys()), format_func=lambda x: umap[x])
        target = next(u for u in users if u["id"] == sel_uid)

        with st.form("admin_update_user_form"):
            roles = ["student", "instructor", "admin"]
            new_role = st.selectbox("Rol", roles, index=roles.index(target["role"]))
            new_active = st.checkbox("Hesap Aktif", value=target["is_active"])
            if st.form_submit_button("Güncelle", type="primary"):
                try:
                    client.admin_update_user(sel_uid, role=new_role, is_active=new_active)
                    st.success("Kullanıcı bilgileri güncellendi.")
                    st.rerun()
                except APIError as exc:
                    st.error(exc.message)

with tab_courses:
    status_opt = st.selectbox("Durum Filtresi", ["Tümü", "published", "draft", "archived"])
    try:
        all_courses = client.list_courses(status=None if status_opt == "Tümü" else status_opt)
        if not all_courses:
            st.info("Kurs bulunamadı.")
        else:
            df_c = pd.DataFrame(
                [
                    {
                        "ID": c["id"],
                        "Başlık": c["title"],
                        "Eğitmen": c["instructor_name"],
                        "Kategori": c["category"],
                        "Durum": c["status"],
                        "Ders": c["lesson_count"],
                        "Kayıt": c["enrollment_count"],
                    }
                    for c in all_courses
                ]
            )
            st.dataframe(df_c, use_container_width=True, hide_index=True)
    except APIError as exc:
        st.error(exc.message)

with tab_ai:
    try:
        logs = client.ai_usage(limit=200)
        if not logs:
            st.info("Henüz kaydedilmiş AI kullanımı bulunmuyor.")
        else:
            df_ai = pd.DataFrame(
                [
                    {
                        "ID": l["id"],
                        "Kullanıcı ID": l["user_id"],
                        "Özellik": l["feature"],
                        "Sağlayıcı": l["provider"],
                        "Model": l["model_name"],
                        "Girdi Token": l["input_tokens"],
                        "Çıktı Token": l["output_tokens"],
                        "Durum": l["status"],
                        "Tarih": l["created_at"],
                    }
                    for l in logs
                ]
            )
            st.dataframe(df_ai, use_container_width=True, hide_index=True)
    except APIError as exc:
        st.error(exc.message)
