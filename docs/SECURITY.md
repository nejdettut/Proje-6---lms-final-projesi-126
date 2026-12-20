# Security & Authorization Architecture

Security in the AI-Powered LMS is enforced centrally on the **FastAPI backend**. Frontend UI visibility checks never substitute for server-side authentication, authorization, or ownership validation.

---

## 1. Password Hashing (Argon2id)

Implemented in [`backend/core/security.py`](../backend/core/security.py):

- Uses `pwdlib.PasswordHash.recommended()` (`pwdlib[argon2]`), which defaults to **Argon2id** with secure memory/time/parallelism parameters and per-password cryptographic salts.
- Plain-text passwords are never stored, returned in schemas (`UserResponse` omits `password_hash`), or written to logs.
- Password changes via `PATCH /api/v1/users/me` require verifying `current_password` before hashing `new_password`.

---

## 2. JWT Lifecycle & Logout Revocation

### Token Issuance & Claims
Tokens are signed with `PyJWT` using `JWT_SECRET_KEY` and `JWT_ALGORITHM` (default `HS256`):

| Claim | Value | Purpose |
|---|---|---|
| `sub` | `str(user.id)` | Authenticated user identifier |
| `email` | `user.email` | User email address |
| `role` | `user.role` | `admin`, `instructor`, or `student` |
| `iat` | Unix timestamp | Issued-at time |
| `exp` | `iat + ACCESS_TOKEN_EXPIRE_MINUTES` | Expiration time (default `30` minutes) |
| `jti` | `uuid.uuid4().hex` | Unique token ID used for revocation |

### Token Validation
[`backend/core/dependencies.py`](../backend/core/dependencies.py) (`get_token_payload` and `get_current_user`) performs:
1. Bearer token extraction via `OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)`.
2. Signature & expiration verification (`decode_access_token`).
3. Revocation check (`is_token_revoked(jti)`).
4. Live database lookup confirming the user still exists (`401` if missing) and `user.is_active` is `True` (`403` if deactivated).

### Immediate Logout Revocation
- `POST /api/v1/auth/logout` extracts the active token payload and calls `revoke_token(payload)`.
- The token's `jti` and `exp` are stored in a thread-safe in-memory revocation map (`_revoked_jtis`) guarded by `_revoked_lock`, with opportunistic pruning of expired entries.
- Subsequent requests using that token immediately fail with `401 UNAUTHORIZED` (`"Token has been revoked. Please log in again."`).
- **Multi-Worker Production Note**: In multi-worker or multi-instance deployments, move `_revoked_jtis` to a shared **Redis** store with key TTL equal to remaining token lifetime.

---

## 3. Backend-Enforced Role & Ownership Matrix

Role enforcement uses `require_roles(*allowed_roles)` in `backend/core/dependencies.py`, while object ownership and enrollment checks live in `backend/services/`:

| Capability / Endpoint | Unauthenticated | Student | Instructor | Admin |
|---|---|---|---|---|
| Register / Login / Health | Yes | Yes | Yes | Yes |
| Browse `published` courses & lessons | Yes | Yes | Yes | Yes |
| View `draft` / `archived` course list | No | No | Own courses (`/courses/my`) | Yes (all) |
| View / update own profile & logout | No | Yes | Yes | Yes |
| List users / change user roles / toggle `is_active` | No | No (`403`) | No (`403`) | Yes (cannot self-deactivate) |
| Create courses | No | No (`403`) | Yes | Yes |
| Update / archive courses, manage lessons | No | No (`403`) | Own courses only (`403` otherwise) | Yes (any course) |
| Enroll in a `published` course | No | Yes | Yes | Yes |
| View course enrollments list | No | No (`403`) | Own courses only | Yes |
| Read full lesson content / mark complete | No | Enrolled in active course | Own courses | Yes |
| Create quizzes / AI quiz generation | No | No (`403`) | Own courses (`create_quiz`) | Yes |
| View quiz questions | No | Enrolled (answer keys hidden) | Own courses (with answer keys) | Yes (with answer keys) |
| Submit quiz | No | Enrolled | Own courses | Yes |
| View quiz results | No | Own attempts only | All attempts in own courses | All attempts |
| AI Summarize / AI Tutor (`lesson_id`) | No | Enrolled & published only | Own courses | Yes |
| AI Answer Analysis | No | Yes | Yes | Yes |
| View AI usage logs (`/ai/usage`) | No | Own logs only | Own logs only | All logs |
| Instructor analytics (`/analytics/instructor`) | No | No (`403`) | Own courses | Own courses |
| System analytics (`/analytics/system`) | No | No (`403`) | No (`403`) | Yes |

---

## 4. Rate Limiting

[`backend/core/security.py`](../backend/core/security.py) implements a thread-safe `SlidingWindowRateLimiter` returning `429 RATE_LIMITED`:

- **Login Limiter (`login_rate_limiter`)**:
  - Applied to `POST /api/v1/auth/login` and `POST /api/v1/auth/token`.
  - Keyed by `{client_ip}:{normalized_email}`.
  - Defaults: `10` attempts per `60` seconds (`LOGIN_RATE_LIMIT_MAX_ATTEMPTS`, `LOGIN_RATE_LIMIT_WINDOW_SECONDS`).
- **AI Endpoint Limiter (`ai_rate_limiter`)**:
  - Applied to `/api/v1/ai/summarize`, `/generate-quiz`, `/analyze-answer`, and `/tutor`.
  - Keyed by `ai:{user_id}`.
  - Defaults: `30` requests per `60` seconds (`AI_RATE_LIMIT_MAX_REQUESTS`, `AI_RATE_LIMIT_WINDOW_SECONDS`).

---

## 5. Input Validation, SQL Injection & Error Hygiene

- **Input Validation**: All request bodies and query parameters are validated with Pydantic v2 (`min_length`, `max_length`, `EmailStr`, regex `pattern`, `Literal` enums, numeric bounds).
- **SQL Injection Defense**: All database operations use SQLAlchemy 2.x parameterized queries (`select(...)`, bound ORM columns). Raw string-interpolated SQL is never used.
- **Stack Trace Suppression**: `register_exception_handlers()` in [`backend/core/exceptions.py`](../backend/core/exceptions.py) intercepts unhandled exceptions and returns a generic `500 INTERNAL_SERVER_ERROR` JSON payload without exposing tracebacks, file paths, or secrets.

---

## 6. API Key & Secret Hygiene

1. `.env` is listed in [`.gitignore`](../.gitignore) and must never be committed.
2. [`.env.example`](../.env.example) contains only non-sensitive placeholder values.
3. Placeholder API keys (`your_gemini_api_key`, `your_groq_api_key`) are explicitly rejected by `is_configured()`.
4. AI SDKs run exclusively on the FastAPI backend—Streamlit never receives or stores `GEMINI_API_KEY`, `GROQ_API_KEY`, or `JWT_SECRET_KEY`.
5. Tokens and API keys are never logged in `ai_usage_logs` or API responses.

---

## 7. Production Security Checklist

- [ ] Replace `JWT_SECRET_KEY` with a cryptographically random secret (>= 32 characters).
- [ ] Set `APP_ENV=production`.
- [ ] Enforce HTTPS / TLS termination in front of both FastAPI and Streamlit.
- [ ] Restrict `CORS_ORIGINS` strictly to your deployed Streamlit origin(s).
- [ ] Store `GEMINI_API_KEY`, `GROQ_API_KEY`, `JWT_SECRET_KEY`, and `DATABASE_URL` in the hosting platform's secret manager.
- [ ] Rotate or remove default seeded demo credentials (`admin@lms.local`, `instructor@lms.local`, `student@lms.local`) on public deployments.
- [ ] Enable Streamlit XSRF protection (`enableXsrfProtection = true` in `.streamlit/config.toml`).
- [ ] Back rate limiters and JTI revocation with Redis if scaling FastAPI to multiple worker processes/replicas.
