$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$pythonExe = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "Sanal ortam bulunamadi, olusturuluyor..." -ForegroundColor Yellow
    python -m venv .venv
    & $pythonExe -m pip install -r requirements.txt
}

if (-not (Test-Path (Join-Path $PSScriptRoot "lms.db"))) {
    Write-Host "Veritabani ve demo veriler hazirlaniyor..." -ForegroundColor Cyan
    & $pythonExe -m scripts.seed_data
}

Write-Host "FastAPI Backend baslatiliyor: http://localhost:8000" -ForegroundColor Green
Start-Process -FilePath $pythonExe -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" -WorkingDirectory $PSScriptRoot

Start-Sleep -Seconds 3

Write-Host "Streamlit Frontend baslatiliyor: http://localhost:8501" -ForegroundColor Green
Start-Process -FilePath $pythonExe -ArgumentList "-m", "streamlit", "run", "app.py", "--server.port", "8501" -WorkingDirectory $PSScriptRoot

Write-Host ""
Write-Host "Uygulama Hazir!" -ForegroundColor Cyan
Write-Host "  Frontend: http://localhost:8501"
Write-Host "  API Docs: http://localhost:8000/docs"
