"""User Profile page: view account info and update name or password."""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.sidebar import get_api_client, require_auth
from frontend.services.api_client import APIError

user = require_auth()
client = get_api_client()

render_page_header("Profilim", "Hesap bilgilerinizi ve şifrenizi yönetin")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Hesap Bilgileri")
    with st.form("profile_name_form"):
        full_name = st.text_input("Ad Soyad", value=user.get("full_name", ""))
        st.text_input("E-posta", value=user.get("email", ""), disabled=True)
        st.text_input("Rol", value=user.get("role", ""), disabled=True)
        if st.form_submit_button("Adı Güncelle", type="primary"):
            try:
                updated = client.update_my_profile(full_name=full_name)
                st.session_state["user"] = updated
                st.success("Profil bilgileriniz güncellendi.")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)

with col2:
    st.subheader("Şifre Değiştir")
    with st.form("profile_password_form"):
        curr_pw = st.text_input("Mevcut Şifre", type="password")
        new_pw = st.text_input("Yeni Şifre (en az 8 karakter)", type="password")
        confirm_pw = st.text_input("Yeni Şifre (Tekrar)", type="password")
        if st.form_submit_button("Şifreyi Güncelle", type="primary"):
            if not curr_pw or not new_pw:
                st.error("Lütfen tüm şifre alanlarını doldurun.")
            elif len(new_pw) < 8:
                st.error("Yeni şifre en az 8 karakter olmalıdır.")
            elif new_pw != confirm_pw:
                st.error("Yeni şifreler eşleşmiyor.")
            else:
                try:
                    client.update_my_profile(current_password=curr_pw, new_password=new_pw)
                    st.success("Şifreniz başarıyla güncellendi.")
                except APIError as exc:
                    st.error(exc.message)
