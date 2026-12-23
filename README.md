# AI-Powered Learning Management System (LMS)

A modular, role-based, full-stack **AI-Powered Learning Management System** built with **FastAPI**, **Streamlit**, **SQLAlchemy**, and **SQLite** (PostgreSQL-ready), featuring dual LLM provider integration (**Google Gemini** and **Groq**).

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Features](#2-features)
3. [Tech Stack](#3-tech-stack)
4. [Architecture Diagram](#4-architecture-diagram)
5. [UI & Platform Overview](#5-ui--platform-overview)
6. [Installation](#6-installation)
7. [Environment Variables](#7-environment-variables)
8. [Database Initialization & Seed Data](#8-database-initialization--seed-data)
9. [Starting the Backend](#9-starting-the-backend)
10. [Starting the Frontend](#10-starting-the-frontend)
11. [API Documentation URLs](#11-api-documentation-urls)
12. [Running Tests](#12-running-tests)
13. [Deployment Guide](#13-deployment-guide)
14. [Detailed Documentation](#14-detailed-documentation)
15. [Development Roadmap](#15-development-roadmap)

---

## 1. Project Overview

**AI-Powered LMS** (`lms-yapayzeka-final`) transforms a foundational Python course management system into a production-structured educational platform. It strictly separates presentation (Streamlit), business logic and authorization (FastAPI + Service Layer), persistence (SQLAlchemy ORM), and generative AI orchestration (Provider Pattern over Gemini and Groq).

The platform serves three distinct user roles, all enforced on the backend:

- **Admin**: Manages users, roles, account activation, course oversight, system-wide analytics, and platform-wide AI usage logs.
- **Instructor**: Authors and publishes courses and ordered lessons, generates draft quizzes with AI, creates and reviews quizzes, and tracks enrolled student progress.
- **Student**: Discovers published courses, enrolls, reads lessons, tracks completion percentages, takes auto-graded quizzes, summarizes lessons with AI, and interacts with an AI Learning Assistant grounded in accessible course material.

---

## 2. Features

### Core LMS & Role-Based Access
- **Authentication & Session Security**: Public student self-registration, JSON & OAuth2 Password Flow login, Argon2id password hashing, JWT access tokens, and immediate server-side token revocation on logout.
- **Role-Based Access Control (RBAC)**: Strict backend enforcement for `admin`, `instructor`, and `student` roles plus resource-ownership checks (instructors can only modify their own courses/lessons/quizzes).
- **Course & Lesson Management**: Course lifecycle (`draft`, `published`, `archived`), search and filtering by keyword/category/level, ordered lessons (`position`), text/video/document links, and draft/publish controls.
- **Enrollment & Progress Tracking**: Idempotent lesson completion, duplicate-enrollment prevention, real-time course completion percentage calculation, and personal learning summaries.
- **Quiz System**: Multiple-choice quizzes linked to courses/lessons, hidden answer keys for students during attempts, automatic grading, detailed answer explanations, and attempt history.

### AI-Powered Capabilities
- **Provider Pattern**: Swappable `BaseAIProvider` interface with `GeminiProvider` (`google-genai`) and `GroqProvider` (`groq`), model configuration via `.env`, and automatic fallback to configured secondary providers.
- **AI Lesson Summarizer**: Produces structured JSON summaries (`short_summary`, `key_concepts`, `important_points`, `learning_outcomes`) tailored by length, level, and language.
- **AI Quiz Generator**: Generates validated multiple-choice questions for instructor review before saving to a course.
- **AI Answer Analysis**: Evaluates open-ended student answers against a reference answer and rubric, returning a 0–100 advisory score, strengths, improvements, and explainable feedback.
- **AI Learning Assistant (Tutor)**: Context-grounded Q&A assistant restricted to lessons the authenticated user is authorized to access, with prompt-injection guardrails.
- **AI Usage Monitoring**: Token and request metadata logging (`ai_usage_logs`) without storing sensitive student prompt text.

---

## 3. Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.12 |
| **Backend API** | FastAPI, Uvicorn |
| **Frontend UI** | Streamlit, Plotly, Pandas |
| **HTTP Client** | HTTPX (`LMSAPIClient`) |
| **Database & ORM** | SQLite (default), SQLAlchemy 2.x (PostgreSQL-ready) |
| **Validation & Settings** | Pydantic v2, `pydantic-settings`, `python-dotenv` |
| **Security & Auth** | `PyJWT` (HS256), `pwdlib[argon2]` (Argon2id), sliding-window rate limiting |
| **AI Providers** | `google-genai` (Google Gemini), `groq` (Groq) |
| **Testing & CI** | `pytest`, `pytest-asyncio`, GitHub Actions |

---

## 4. Architecture Diagram

```text
                       USER (Browser)
                             |
                             v
               STREAMLIT FRONTEND (:8501)
             (Pages, Components, LMSAPIClient)
                             |
                     HTTPS / REST JSON
                   (Bearer JWT Token)
                             |
                             v
                FASTAPI BACKEND (:8000)
                (/api/v1/* + /health)
                             |
         +-------------------+-------------------+
         |                   |                   |
         v                   v                   v
   CORE & SECURITY     SERVICE LAYER         AI SERVICE
  (Argon2id, JWT,      (Courses, Lessons,   (ai_service.py,
   RBAC, Rate Limit)    Progress, Quizzes)   Prompts, Parser)
         |                   |                   |
         +---------+---------+                   +----> Google Gemini API
                   |                             |
                   v                             +----> Groq API
            DATABASE LAYER
          (SQLAlchemy 2.x ORM)
                   |
                   v
       SQLite (lms.db) / PostgreSQL
```

> **Architectural Rule**: Streamlit never connects directly to SQLite/SQLAlchemy and never holds AI API keys. All data and AI requests flow through FastAPI `/api/v1` endpoints.

---

## 5. UI & Platform Overview

The Streamlit interface uses a cohesive educational SaaS theme defined in [`.streamlit/config.toml`](.streamlit/config.toml) and [`frontend/styles/theme.py`](frontend/styles/theme.py):

- **Design Palette**: Primary `#2563EB`, Secondary `#0F172A`, Accent `#14B8A6`, Background `#F8FAFC`, Surface `#FFFFFF`.
- **Role-Based Navigation**:
  - **Dashboard**: Role-specific metrics and quick actions (enrolled courses & progress for Students; authored courses & enrollments for Instructors; system & AI metrics for Admins).
  - **Courses & My Learning**: Searchable course catalog, enrollment controls, lesson viewer, completion toggles, and inline AI summarization.
  - **AI Assistant**: Lesson-scoped Q&A chat interface with level/language controls and clear AI disclaimers.
  - **Quizzes**: Interactive multiple-choice quiz runner, instant score breakdown, explanations, and attempt history.
  - **Instructor Studio**: Course/lesson authoring, AI quiz generation with instructor review before publishing, and student enrollment/progress views.
  - **Admin Panel**: User role and activation management, platform analytics charts, and AI usage audit logs.
  - **Profile**: Account details and self-service password updates.

---

## 6. Installation

### Prerequisites
- Python **3.12** (3.11+ compatible)
- `pip` and `venv`

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai-powered-lms
   ```

2. **Create and activate a virtual environment**

   On Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   On macOS / Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set a strong `JWT_SECRET_KEY` along with at least one AI provider key (`GEMINI_API_KEY` and/or `GROQ_API_KEY`).

---

## 7. Environment Variables

All settings are validated centrally via Pydantic in [`backend/core/config.py`](backend/core/config.py). See [`.env.example`](.env.example) for a ready-to-copy template.

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Application environment (`development`, `production`, `test`) |
| `APP_NAME` | `AI-Powered LMS` | FastAPI application title |
| `APP_VERSION` | `1.0.0` | Application semantic version |
| `DATABASE_URL` | `sqlite:///./lms.db` | SQLAlchemy database connection URL |
| `GEMINI_API_KEY` | `""` | Google Gemini API key (backend only) |
| `GROQ_API_KEY` | `""` | Groq API key (backend only) |
| `JWT_SECRET_KEY` | *(dev fallback)* | Secret key for signing JWTs (**must** be replaced in production) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | JWT token lifetime in minutes |
| `AI_PROVIDER` | `gemini` | Default AI provider (`gemini` or `groq`) |
| `AI_MODEL` | `gemini-2.5-flash` | Gemini model identifier |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model identifier |
| `AI_TIMEOUT_SECONDS` | `30` | Provider HTTP timeout in seconds |
| `BACKEND_URL` | `http://localhost:8000` | Backend base URL used by Streamlit `LMSAPIClient` |
| `CORS_ORIGINS` | `http://localhost:8501,http://127.0.0.1:8501` | Comma-separated allowed CORS origins |
| `LOGIN_RATE_LIMIT_MAX_ATTEMPTS` | `10` | Max login attempts per IP+email in the window |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | `60` | Login rate-limit sliding window (seconds) |
| `AI_RATE_LIMIT_MAX_REQUESTS` | `30` | Max AI requests per user in the window |
| `AI_RATE_LIMIT_WINDOW_SECONDS` | `60` | AI rate-limit sliding window (seconds) |

---

## 8. Database Initialization & Seed Data

Initialize the SQLite schema and verify connectivity:

```bash
python -m scripts.init_db
```

Populate idempotent demo data (users, two published courses, lessons, a sample quiz, an enrollment, and initial lesson progress):

```bash
python -m scripts.seed_data
```

### Demo Credentials

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@lms.com` | `Admin123!` |
| **Instructor** | `instructor@lms.com` | `Instructor123!` |
| **Student** | `student@lms.com` | `Student123!` |

> **Note**: Change or disable demo accounts before deploying to a public production environment.

---

## 9. Starting the Backend

Start the FastAPI server with Uvicorn:

```bash
uvicorn backend.main:app --reload
```

Or bind explicitly to host/port:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Verify the backend is healthy:

```bash
curl http://localhost:8000/health
```

---

## 10. Starting the Frontend

In a separate terminal (with `.venv` activated and `BACKEND_URL` pointing to the running FastAPI instance):

```bash
streamlit run app.py
```

The Streamlit UI will be available at `http://localhost:8501`.

---

## 11. API Documentation URLs

| Service / Resource | URL |
|---|---|
| **Streamlit Frontend** | `http://localhost:8501` |
| **FastAPI Backend Base** | `http://localhost:8000` |
| **API v1 Prefix** | `http://localhost:8000/api/v1` |
| **Swagger UI (Interactive)** | `http://localhost:8000/docs` |
| **ReDoc Documentation** | `http://localhost:8000/redoc` |
| **Root Health Check** | `http://localhost:8000/health` |
| **API v1 Health Check** | `http://localhost:8000/api/v1/health` |

---

## 12. Running Tests

Run the automated test suite with `pytest` (all AI tests use mock providers so no external API keys or network calls are required):

```bash
pytest
```

Run with verbose output:

```bash
pytest -v
```

Run a specific test module:

```bash
pytest tests/test_auth.py -v
```

---

## 13. Deployment Guide

In production, deploy the **FastAPI Backend** and **Streamlit Frontend** as two separate services:

1. **Backend Service**: Deploy FastAPI with `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`, backed by a persistent database (PostgreSQL recommended over ephemeral SQLite).
2. **Frontend Service**: Deploy Streamlit with `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`, setting `BACKEND_URL` to your HTTPS backend URL.
3. **Security**: Set a strong `JWT_SECRET_KEY`, restrict `CORS_ORIGINS` to your frontend domain, configure secrets in your hosting provider's secret manager, and enforce HTTPS.

For complete deployment steps, environment separation, PostgreSQL migration notes, and a smoke-test checklist, see [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

## 14. Detailed Documentation

- [Architecture & Design Principles](docs/ARCHITECTURE.md)
- [REST API Reference (`/api/v1`)](docs/API.md)
- [Database Schema & Progress Formula](docs/DATABASE.md)
- [AI Features & Provider Pattern](docs/AI_FEATURES.md)
- [Security & Authorization Model](docs/SECURITY.md)
- [Deployment & Smoke Test Guide](docs/DEPLOYMENT.md)

---

## 15. Development Roadmap

### Version 1.0 (MVP)
- Role-based authentication (`admin`, `instructor`, `student`) with Argon2id and JWT revocation
- Course and ordered lesson management (`draft`, `published`, `archived`)
- Student enrollments and real-time lesson completion progress tracking
- Multiple-choice quiz system with automatic grading and attempt history
- Dual-provider AI integration (Gemini & Groq): Lesson Summarizer, Quiz Generator, Answer Analysis, Learning Assistant, and Usage Logging
- Multi-role Streamlit SaaS interface, automated `pytest` suite, CI workflow, and deployment configuration

### Version 1.1
- Course completion certificates
- Course ratings and student reviews
- In-app notifications
- Instructor performance and cohort reports
- Persistent AI tutor conversation history
- Advanced full-text search and filtering

### Version 2.0
- Full PostgreSQL production migration with Alembic schema migrations
- Redis caching and distributed rate-limit / token-revocation stores
- RAG-based (Retrieval-Augmented Generation) course assistant and PDF content indexing
- Personalized course recommendations and advanced learning analytics
- Multi-language UI localization and multi-tenant organization management

---

## Vercel'e dağıtım

Aynı proje Vercel'de tek proje olarak çalışır. Streamlit arayüzü değişmeden durur; Vercel'de `public/` altındaki statik arayüz ve `api/index.py` FastAPI fonksiyonu kullanılır. Vercel bağımlılıkları `api/requirements.txt` dosyasından, Python sürümü (3.12) `api/.python-version` dosyasından okunur; kökteki `requirements.txt` Streamlit ve yerel geliştirme içindir.

1. Vercel'de **Add New > Project** ile bu depoyu içe aktarın (Root Directory: `vercel.json` dosyasının bulunduğu klasör, Framework Preset: Other).
2. **Storage** sekmesinden **Neon Postgres** oluşturup projeye bağlayın (`DATABASE_URL` / `POSTGRES_URL` otomatik eklenir).
3. **Settings > Environment Variables** bölümüne `GEMINI_API_KEY` ve/veya `GROQ_API_KEY` ile en az 32 karakterlik `JWT_SECRET_KEY` girin.
4. **Redeploy** edin. İlk istekte tablolar ve (veritabanı boşsa) demo verisi oluşturulur.

Kontrol: `https://<proje>.vercel.app/api/v1/health`

Notlar:

- Demo hesapların parolaları herkese açıktır. Gerçek kullanımda ilk dağıtımdan **önce** `SEED_ADMIN_PASSWORD` girin veya `SEED_DEMO_DATA=false` yapın.
- Postgres bağlanmazsa geçici `/tmp` SQLite kullanılır; veriler kalıcı olmaz.
- Oturum iptali (çıkış) veritabanında tutulur. İstek sınırlama (rate limit) her fonksiyon örneğinde ayrı sayılır.
- Yerelde arayüzü denemek için Vercel CLI ile `vercel dev` kullanın.
