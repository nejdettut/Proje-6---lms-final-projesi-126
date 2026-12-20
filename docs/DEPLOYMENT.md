# Deployment Guide

This guide covers deploying the **AI-Powered LMS** platform with separate **FastAPI Backend** and **Streamlit Frontend** services, configuring secrets and CORS, migrating to persistent storage/PostgreSQL, and verifying the deployment with a smoke test checklist.

---

## 1. Deployment Architecture

```text
                       GitHub Repository
                               |
          +--------------------+--------------------+
          |                                         |
          v                                         v
  Streamlit Frontend                        FastAPI Backend
  (app.py :8501)                            (backend.main:app :8000)
          |                                         |
          +-------- HTTPS / REST JSON ------------->+
                    (BACKEND_URL)                   |
                                      +-------------+-------------+
                                      |                           |
                                      v                           v
                              Managed PostgreSQL          Google Gemini /
                             (or Persistent Disk)            Groq APIs
```

Deploying FastAPI and Streamlit as **two independent services** allows independent scaling, clean secret isolation (AI keys and DB credentials remain on the backend only), and proper HTTPS CORS boundaries.

---

## 2. Service Configuration & Startup Commands

### 2.1 Backend Service (FastAPI)
- **Start Command**:
  ```bash
  uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}
  ```
- **Health Check Path**: `/health` or `/api/v1/health`
- **Database Initialization** (run once or on release command):
  ```bash
  python -m scripts.init_db
  # Optional for demo environments only:
  python -m scripts.seed_data
  ```

### 2.2 Frontend Service (Streamlit)
- **Start Command**:
  ```bash
  streamlit run app.py --server.port ${PORT:-8501} --server.address 0.0.0.0
  ```
- **Configuration**: [`.streamlit/config.toml`](../.streamlit/config.toml) sets `headless = true` and `enableXsrfProtection = true`.

---

## 3. Environment Variables & Secrets Separation

Configure secrets using your hosting platform's secret manager (never commit `.env`).

### Backend Environment Variables
| Variable | Production Requirement |
|---|---|
| `APP_ENV` | `production` |
| `DATABASE_URL` | Managed PostgreSQL URL (e.g., `postgresql+psycopg://...`) or persistent-volume SQLite path |
| `JWT_SECRET_KEY` | Strong random 32+ char secret (e.g., `python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `JWT_ALGORITHM` | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` (or per organization policy) |
| `GEMINI_API_KEY` | Backend-only Gemini API key |
| `GROQ_API_KEY` | Backend-only Groq API key |
| `AI_PROVIDER` | `gemini` or `groq` |
| `AI_MODEL` | e.g., `gemini-2.5-flash` |
| `GROQ_MODEL` | e.g., `llama-3.3-70b-versatile` |
| `AI_TIMEOUT_SECONDS` | `30` |
| `CORS_ORIGINS` | Exact deployed Streamlit origin(s), e.g., `https://lms-app.example.com` |
| `LOGIN_RATE_LIMIT_MAX_ATTEMPTS` | `10` |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | `60` |
| `AI_RATE_LIMIT_MAX_REQUESTS` | `30` |
| `AI_RATE_LIMIT_WINDOW_SECONDS` | `60` |

### Frontend Environment Variables
| Variable | Production Requirement |
|---|---|
| `BACKEND_URL` | Public HTTPS base URL of the FastAPI backend (e.g., `https://lms-api.example.com`) |

> **Important**: Never copy `GEMINI_API_KEY`, `GROQ_API_KEY`, `JWT_SECRET_KEY`, or `DATABASE_URL` into the Streamlit frontend service environment.

---

## 4. CORS & HTTPS

1. **HTTPS**: Terminate TLS at your platform load balancer / reverse proxy (Render, Railway, Fly.io, Cloud Run, Nginx/Caddy) so both `BACKEND_URL` and the Streamlit URL use `https://`.
2. **CORS**: Set `CORS_ORIGINS` to a comma-separated list of exact allowed origins (no trailing slashes, no wildcard `*` in production):
   ```env
   CORS_ORIGINS=https://your-streamlit-app.example.com
   ```

---

## 5. Persistent Storage & PostgreSQL Guidance

- **Warning on Ephemeral Filesystems**: Container platforms (e.g., Render free tier, Cloud Run, Heroku, Streamlit Community Cloud) reset ephemeral local filesystems on redeploy or restart. Storing `lms.db` on an ephemeral disk **will cause data loss**.
- **Recommended Production Setup**: Provision a managed **PostgreSQL** database and set `DATABASE_URL=postgresql+psycopg://...` (with `psycopg[binary]` installed).
- **Single-Node SQLite Alternative**: If deploying SQLite intentionally for low-traffic demos, mount a persistent disk/volume (e.g., `/data/lms.db` with `DATABASE_URL=sqlite:////data/lms.db`) and run a single Uvicorn worker (`--workers 1`) to avoid SQLite write lock contention.

---

## 6. Post-Deployment Smoke Test Checklist

Run through the following end-to-end checks after every production deployment:

1. **Health Check**: `GET https://<backend>/health` and `GET https://<backend>/api/v1/health` return `200 OK` with `"database": "connected"`.
2. **API Docs Accessibility**: Verify `/docs` (or restrict if internal-only) loads cleanly over HTTPS.
3. **Frontend Connectivity**: Open the Streamlit URL and confirm no backend connection errors appear.
4. **Authentication**:
   - Register a new student account.
   - Log in and confirm JWT authentication succeeds (`GET /api/v1/auth/me`).
5. **Instructor Workflow**:
   - Log in as Instructor, create a course, add a lesson, generate AI quiz questions (`POST /api/v1/ai/generate-quiz`), save the quiz, and publish the course.
6. **Student Workflow**:
   - Enroll in the published course (`POST /api/v1/enrollments`).
   - Open the lesson, run **AI Summarize** (`POST /api/v1/ai/summarize`), and ask the **AI Tutor** (`POST /api/v1/ai/tutor`).
   - Mark the lesson complete (`POST /api/v1/progress/lessons/{id}/complete`) and verify progress percentage updates accurately.
   - Submit the quiz (`POST /api/v1/quizzes/{id}/submit`) and verify graded score persistence.
7. **Admin & Security**:
   - Log in as Admin and check `GET /api/v1/analytics/system` and `GET /api/v1/ai/usage`.
   - Log out (`POST /api/v1/auth/logout`) and confirm reusing the revoked token returns `401 Unauthorized`.
