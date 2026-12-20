@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   AI-Powered LMS Baslatiliyor...
echo ============================================

if not exist ".venv\Scripts\python.exe" (
    echo [HATA] .venv bulunamadi. Sanal ortam olusturuluyor...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

if not exist "lms.db" (
    echo Veritabani olusturuluyor ve demo veriler yukleniyor...
    ".venv\Scripts\python.exe" -m scripts.seed_data
)

echo FastAPI Backend baslatiliyor (http://localhost:8000)...
start "LMS Backend (FastAPI)" cmd /k "cd /d ""%~dp0"" && "".venv\Scripts\python.exe"" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo Streamlit Frontend baslatiliyor (http://localhost:8501)...
start "LMS Frontend (Streamlit)" cmd /k "cd /d ""%~dp0"" && "".venv\Scripts\python.exe"" -m streamlit run app.py --server.port 8501"

echo.
echo Hazir! Tarayicinizda su adresleri acabilirsiniz:
echo   Uygulama: http://localhost:8501
echo   API Docs: http://localhost:8000/docs
echo.
pause
