# System Architecture

This document describes the layered architecture, design principles, component boundaries, and directory structure of the **AI-Powered LMS** platform.

---

## 1. Layered Architecture Overview

The system follows a strict, modular, API-first layered architecture:

```text
+-----------------------------------------------------------------------+
|                        PRESENTATION LAYER                             |
|   Streamlit Frontend (app.py, frontend/pages/*, frontend/components/*)|
|   - Renders UI, forms, charts, and role-based navigation              |
|   - Holds JWT access token in Streamlit session state                 |
|   - Communicates exclusively via frontend/services/api_client.py      |
+-----------------------------------+-----------------------------------+
                                    |
                            HTTP / JSON (Bearer JWT)
                                    |
                                    v
+-----------------------------------------------------------------------+
|                         API / TRANSPORT LAYER                         |
|   FastAPI Application (backend/main.py, backend/api/*)                |
|   - Exposes versioned REST endpoints under /api/v1                    |
|   - Validates payloads with Pydantic v2 (backend/schemas/*)           |
|   - Enforces auth, RBAC, and rate limiting (backend/core/*)           |
|   - Maps domain exceptions to clean JSON error responses              |
+-----------------------------------+-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|                        BUSINESS SERVICE LAYER                         |
|   Domain Services (backend/services/*) & AI Orchestration (ai_service)|
|   - auth_service, course_service, lesson_service, enrollment_service, |
|     progress_service, quiz_service, analytics_service                 |
|   - AIService orchestrates prompts, providers, parsing, & token logs  |
+-------------------+-------------------------------+-------------------+
                    |                               |
                    v                               v
+-----------------------------------+   +-------------------------------+
|          DATA ACCESS LAYER        |   |       AI PROVIDER LAYER       |
|   database.py & models.py         |   |   ai/providers/*              |
|   - SQLAlchemy 2.x ORM            |   |   - BaseAIProvider interface  |
|   - Scoped DB sessions (get_db)   |   |   - GeminiProvider            |
|   - SQLite (default) / PostgreSQL |   |   - GroqProvider              |
+-----------------------------------+   +-------------------------------+
```

---

## 2. Layer Responsibilities

### 2.1 Presentation Layer (`app.py`, `frontend/`)
- **HTTP-Only Boundary**: [`frontend/services/api_client.py`](../frontend/services/api_client.py) (`LMSAPIClient`) wraps `httpx.Client` to communicate with FastAPI `/api/v1` endpoints.
- **No Direct DB or AI Access**: Streamlit never imports `database.py`, `models.py`, `ai_service.py`, or AI provider SDKs.
- **Consistent Design System**: [`frontend/styles/theme.py`](../frontend/styles/theme.py) and [`.streamlit/config.toml`](../.streamlit/config.toml) define the palette, card layouts, badges, and metric widgets.

### 2.2 API & Core Layer (`backend/main.py`, `backend/api/`, `backend/core/`, `backend/schemas/`)
- **Application Factory**: [`backend/main.py`](../backend/main.py) defines `create_app()`, configures CORS middleware from `Settings.cors_origin_list`, runs `init_db()` in the FastAPI lifespan hook, registers global exception handlers, exposes `/health` and `/api/v1/health`, and mounts all nine `/api/v1` routers.
- **Thin Route Handlers**: Files in `backend/api/` parse HTTP inputs, apply FastAPI dependencies (`get_current_user`, `get_optional_current_user`, `require_roles`), enforce rate limits where applicable, and delegate business logic to `backend/services/` or `AIService`.
- **Configuration**: [`backend/core/config.py`](../backend/core/config.py) uses `pydantic-settings` (`BaseSettings`) with `@lru_cache` (`get_settings()`) to load `.env` variables and resolve relative SQLite paths against `PROJECT_ROOT`.
- **Exception Handling**: [`backend/core/exceptions.py`](../backend/core/exceptions.py) defines `LMSException` subclasses (`NotFoundError`, `PermissionDeniedError`, `AuthenticationError`, `ConflictError`, `RateLimitError`, `AIServiceError`) and a global unhandled-exception catch-all returning:
  ```json
  {
    "detail": "Human-readable message",
    "error_code": "ERROR_CODE"
  }
  ```
  Internal Python tracebacks are never returned to API clients.

### 2.3 Business Service Layer (`backend/services/`, `ai_service.py`)
- **Domain Services**: Encapsulate all database queries, ownership checks (`ensure_course_owner_or_admin`), lesson access checks (`ensure_user_can_access_lesson`), progress math, and quiz grading (`quiz_service.py`).
- **AI Facade**: [`ai_service.py`](../ai_service.py) (`AIService`) coordinates prompt construction (`ai/prompts/`), provider selection and fallback (`ai/providers/`), JSON extraction/validation (`ai/utils/response_parser.py`), and usage logging (`ai/utils/token_tracker.py`).

### 2.4 Data Access Layer (`database.py`, `models.py`)
- [`database.py`](../database.py) configures the SQLAlchemy `engine`, enables `PRAGMA foreign_keys=ON` for SQLite connections, defines `SessionLocal`, and provides `get_db()`, `init_db()`, and `check_db_connection()`.
- [`models.py`](../models.py) defines all 10 SQLAlchemy 2.x ORM models using `Mapped` and `mapped_column` with timezone-aware UTC timestamps (`utc_now`).

---

## 3. Architectural Design Principles

1. **Streamlit Never Touches the Database**: All persistence flows through FastAPI REST endpoints.
2. **Backend-Enforced Security**: Authentication, role checks (`require_roles`), and object ownership checks live in FastAPI dependencies and services—never solely in UI visibility logic.
3. **Secret Isolation**: AI API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`) and `JWT_SECRET_KEY` exist only on the backend.
4. **Provider-Agnostic AI**: `AIService` depends on the `BaseAIProvider` abstraction, allowing seamless switching or fallback between Gemini, Groq, and test mocks.
5. **Strict Schema Validation**: Every API request/response and structured LLM output is validated through Pydantic v2 models.
6. **Separation of Concerns**: Route handlers handle HTTP; services handle business rules; ORM models handle persistence.
7. **Standardized Error Contract**: Controlled `LMSException` responses return consistent `{detail, error_code}` JSON payloads.
8. **PostgreSQL Portability**: Models avoid SQLite-only types, use standard foreign keys and unique constraints, and isolate SQLite-specific `check_same_thread` / `PRAGMA` setup in `database.py`.
9. **Root File Preservation**: `app.py`, `ai_service.py`, `database.py`, `models.py`, `requirements.txt`, `.env`, and `README.md` are preserved at the repository root for backward compatibility and clear entrypoints.
10. **Testability**: Dependencies (`get_db`, `get_ai_service`) and provider constructors support clean injection for isolated `pytest` execution.

---

## 4. Folder Structure

```text
PROJE 6 - FİNAL PROJESİ - lms - 126/
├── app.py                              # Streamlit application entrypoint
├── ai_service.py                       # Root AI orchestration facade (AIService)
├── database.py                         # SQLAlchemy engine, SessionLocal, init_db, get_db
├── models.py                           # All 10 SQLAlchemy ORM models
├── requirements.txt                    # Python dependencies
├── .env                                # Local secrets (gitignored)
├── .env.example                        # Safe environment variable template
├── .gitignore                          # Excludes .env, *.db, .venv, caches
├── LMS_AI_MASTER_PLAN.md               # Master architectural & product specification
├── README.md                           # Project overview and quickstart
│
├── .streamlit/
│   └── config.toml                     # Streamlit theme, server, and XSRF config
│
├── .github/
│   └── workflows/
│       └── tests.yml                   # GitHub Actions CI test pipeline
│
├── backend/
│   ├── __init__.py
│   ├── main.py                         # FastAPI app factory, CORS, health, router mount
│   ├── api/                            # FastAPI route modules (/api/v1/*)
│   │   ├── auth.py                     # /auth (register, login, token, me, logout)
│   │   ├── users.py                    # /users (list, update own profile, admin update)
│   │   ├── courses.py                  # /courses (CRUD, archive, /my)
│   │   ├── lessons.py                  # /courses/{id}/lessons & /lessons/{id}
│   │   ├── enrollments.py              # /enrollments (enroll, /me, /course/{id})
│   │   ├── progress.py                 # /progress (complete lesson, course & summary)
│   │   ├── quizzes.py                  # /quizzes (create, detail, submit, results)
│   │   ├── ai.py                       # /ai (summarize, generate-quiz, analyze-answer, tutor, usage)
│   │   └── analytics.py                # /analytics (/system, /instructor)
│   ├── core/                           # Cross-cutting infrastructure
│   │   ├── config.py                   # Pydantic Settings & environment loading
│   │   ├── security.py                 # Argon2id, PyJWT, JTI revocation, rate limiter
│   │   ├── dependencies.py             # OAuth2 scheme, get_current_user, require_roles
│   │   └── exceptions.py               # LMSException hierarchy & global handlers
│   ├── schemas/                        # Pydantic v2 request/response schemas
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── course.py
│   │   ├── lesson.py
│   │   ├── enrollment.py
│   │   ├── quiz.py
│   │   └── ai.py
│   └── services/                       # Domain business logic
│       ├── auth_service.py
│       ├── course_service.py
│       ├── lesson_service.py
│       ├── enrollment_service.py
│       ├── progress_service.py
│       ├── quiz_service.py
│       └── analytics_service.py
│
├── ai/
│   ├── providers/
│   │   ├── base_provider.py            # BaseAIProvider ABC & AIProviderResponse
│   │   ├── gemini_provider.py          # Google Gemini provider (google-genai)
│   │   └── groq_provider.py            # Groq provider (groq)
│   ├── prompts/
│   │   ├── summary_prompt.py           # Lesson summarization system & user prompts
│   │   ├── quiz_prompt.py              # Multiple-choice quiz generation prompts
│   │   ├── feedback_prompt.py          # Open-ended answer evaluation prompts
│   │   └── tutor_prompt.py             # Context-grounded tutor prompt + injection defense
│   └── utils/
│       ├── response_parser.py          # JSON extraction & Pydantic output validation
│       └── token_tracker.py            # AIUsageLog persistence & listing
│
├── frontend/
│   ├── pages/                          # Streamlit multipage views
│   ├── components/                     # Reusable UI widgets
│   ├── services/
│   │   └── api_client.py               # LMSAPIClient (HTTPX wrapper for FastAPI)
│   └── styles/
│       └── theme.py                    # CSS design system & color tokens
│
├── scripts/
│   ├── init_db.py                      # CLI script to create tables & verify DB
│   └── seed_data.py                    # Idempotent demo user/course/quiz seeder
│
├── tests/                              # Automated pytest suite (API, RBAC, AI mocks)
│
└── docs/                               # Technical documentation
    ├── ARCHITECTURE.md
    ├── API.md
    ├── DATABASE.md
    ├── AI_FEATURES.md
    ├── SECURITY.md
    └── DEPLOYMENT.md
```
