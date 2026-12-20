"""Main Streamlit application entrypoint for AI-Powered LMS.

Preserved at project root as required by LMS_AI_MASTER_PLAN.md.
Handles authentication, role-based page navigation, and backend health checks.
"""

from __future__ import annotations

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.sidebar import (
    clear_session,
    get_api_client,
    get_current_user,
    render_sidebar_profile,
)
from frontend.services.api_client import APIError
from frontend.services.cloud_bootstrap import (
    ensure_backend_running,
    sync_streamlit_secrets,
)
from frontend.styles.theme import apply_custom_theme

st.set_page_config(
    page_title="AI-Powered LMS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

sync_streamlit_secrets()
ensure_backend_running()
apply_custom_theme()


def _render_auth_screen() -> None:
    render_page_header(
        "AI-Powered Learning Management System",
        "Yapay zeka destekli kişiselleştirilmiş eğitim, kurs yönetimi ve değerlendirme platformu",
    )

    client = get_api_client()
    try:
        health = client.health()
        st.caption(
            f"Sistem Durumu: **Çevrimiçi** • Veritabanı: **{health.get('database')}** • "
            f"Varsayılan AI Sağlayıcı: **{health.get('ai_provider')}**"
        )
    except APIError as exc:
        st.error(exc.message)

    col_left, col_center, col_right = st.columns([1, 2, 1])
    with col_center:
        tab_login, tab_register = st.tabs(["Giriş Yap", "Kayıt Ol"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("E-posta", placeholder="ornek@lms.com")
                password = st.text_input("Şifre", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Giriş Yap", type="primary", use_container_width=True)
                if submitted:
                    if not email or not password:
                        st.error("Lütfen e-posta ve şifre alanlarını doldurun.")
                    else:
                        with st.spinner("Giriş yapılıyor..."):
                            try:
                                result = client.login(email, password)
                                st.session_state["access_token"] = result["access_token"]
                                st.session_state["user"] = result["user"]
                                st.success("Giriş başarılı! Yönlendiriliyorsunuz...")
                                st.rerun()
                            except APIError as exc:
                                st.error(exc.message)

            with st.expander("Demo Hesapları (seed_data.py çalıştırıldıysa)"):
                st.code(
                    "Admin:      admin@lms.com / Admin123!\n"
                    "Instructor: instructor@lms.com / Instructor123!\n"
                    "Student:    student@lms.com / Student123!",
                    language="text",
                )

        with tab_register:
            with st.form("register_form"):
                full_name = st.text_input("Ad Soyad", placeholder="Ahmet Yılmaz")
                reg_email = st.text_input("E-posta Adresi", placeholder="ahmet@lms.com")
                reg_password = st.text_input("Şifre (en az 8 karakter)", type="password")
                reg_password_confirm = st.text_input("Şifre (Tekrar)", type="password")
                reg_submitted = st.form_submit_button(
                    "Öğrenci Hesabı Oluştur", type="primary", use_container_width=True
                )
                if reg_submitted:
                    if not full_name or not reg_email or not reg_password:
                        st.error("Lütfen tüm alanları doldurun.")
                    elif len(reg_password) < 8:
                        st.error("Şifre en az 8 karakter olmalıdır.")
                    elif reg_password != reg_password_confirm:
                        st.error("Şifreler eşleşmiyor.")
                    else:
                        with st.spinner("Hesap oluşturuluyor..."):
                            try:
                                client.register(full_name, reg_email, reg_password)
                                st.success("Kayıt tamamlandı! Şimdi Giriş Yap sekmesinden giriş yapabilirsiniz.")
                            except APIError as exc:
                                st.error(exc.message)


def main() -> None:
    """Route between authentication screen and role-based LMS pages."""
    user = get_current_user()
    token = st.session_state.get("access_token")

    if not user or not token:
        _render_auth_screen()
        return

    # Verify token is still valid when navigating
    try:
        fresh_user = get_api_client().me()
        st.session_state["user"] = fresh_user
        user = fresh_user
    except APIError as exc:
        if exc.status_code == 401:
            clear_session()
            st.warning("Oturum süreniz doldu. Lütfen yeniden giriş yapın.")
            st.rerun()

    render_sidebar_profile()

    role = user.get("role", "student")
    pages = [
        st.Page("frontend/pages/1_Dashboard.py", title="Dashboard", icon="📊", default=True),
        st.Page("frontend/pages/2_Courses.py", title="Kurs Kataloğu", icon="📚"),
        st.Page("frontend/pages/3_My_Learning.py", title="Öğrenimim", icon="🎓"),
        st.Page("frontend/pages/4_AI_Assistant.py", title="AI Asistan", icon="🤖"),
        st.Page("frontend/pages/5_Quizzes.py", title="Quizler", icon="📝"),
    ]
    if role in ("instructor", "admin"):
        pages.append(st.Page("frontend/pages/6_Instructor.py", title="Eğitmen Paneli", icon="🧑‍🏫"))
    if role == "admin":
        pages.append(st.Page("frontend/pages/7_Admin.py", title="Yönetici Paneli", icon="🛡️"))
    pages.append(st.Page("frontend/pages/8_Profile.py", title="Profilim", icon="👤"))

    nav = st.navigation(pages)
    nav.run()


if __name__ == "__main__":
    main()
