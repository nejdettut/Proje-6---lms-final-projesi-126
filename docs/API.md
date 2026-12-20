# REST API Reference

The AI-Powered LMS backend exposes a versioned RESTful JSON API under `/api/v1`, built with FastAPI and validated with Pydantic v2.

- **Base URL (Local)**: `http://localhost:8000`
- **API v1 Prefix**: `/api/v1`
- **Interactive Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

## 1. Authentication & Error Format

### Bearer Token Authentication
Protected endpoints require a JWT access token in the HTTP `Authorization` header:

```http
Authorization: Bearer <access_token>
```

Tokens are obtained via `POST /api/v1/auth/login` (JSON) or `POST /api/v1/auth/token` (OAuth2 Password Flow form data for Swagger UI).

### Standard Error Response
All domain and unexpected errors return a consistent JSON structure:

```json
{
  "detail": "You do not have permission for this action.",
  "error_code": "FORBIDDEN"
}
```

| HTTP Status | `error_code` | Meaning |
|---|---|---|
| `400` | `LMS_ERROR` / `COURSE_NOT_OPEN` / `CURRENT_PASSWORD_REQUIRED` / `SELF_DEACTIVATION_FORBIDDEN` / `LESSON_COURSE_MISMATCH` / `QUIZ_EMPTY` / `INVALID_QUIZ_ANSWERS` | Business rule or request state error |
| `401` | `UNAUTHORIZED` | Missing, invalid, expired, or revoked JWT, or wrong credentials |
| `403` | `FORBIDDEN` | Insufficient role, non-owner access, inactive user, or unenrolled student |
| `404` | `NOT_FOUND` | Requested entity does not exist |
| `409` | `CONFLICT` | Duplicate email or duplicate course enrollment |
| `422` | *(FastAPI default)* | Pydantic request validation error |
| `429` | `RATE_LIMITED` / `AI_QUOTA_EXCEEDED` | Login/AI rate limit or provider quota exceeded |
| `502` | `AI_AUTH_ERROR` / `AI_EMPTY_RESPONSE` / `AI_INVALID_JSON` / `AI_INVALID_SCHEMA` / `AI_PROVIDER_ERROR` | Upstream AI provider failure or malformed response |
| `503` | `AI_KEY_MISSING` / `AI_SERVICE_ERROR` | No configured AI provider available |
| `504` | `AI_TIMEOUT` | Upstream AI provider timed out |
| `500` | `INTERNAL_SERVER_ERROR` / `AI_MODEL_MISSING` / `AI_SDK_MISSING` | Unexpected internal error (stack traces suppressed) |

---

## 2. Complete Endpoint Reference

### Health

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `GET` | `/health` | None | Public | Root health & database connectivity check |
| `GET` | `/api/v1/health` | None | Public | API v1 health, DB status, version, environment, active AI provider |

### Authentication (`/api/v1/auth`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `POST` | `/api/v1/auth/register` | None | Public | Register a new `student` account (`201 Created`) |
| `POST` | `/api/v1/auth/login` | None | Public | Authenticate via JSON email/password & return JWT (`login_rate_limiter`) |
| `POST` | `/api/v1/auth/token` | None | Public | OAuth2 form-data login for Swagger UI (`login_rate_limiter`) |
| `GET` | `/api/v1/auth/me` | Bearer | Any active user | Return current authenticated user profile |
| `POST` | `/api/v1/auth/logout` | Bearer | Any active user | Revoke active JWT `jti` immediately |

### Users (`/api/v1/users`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/users` | Bearer | `admin` | List all users (optional `?role=admin\|instructor\|student`) |
| `PATCH` | `/api/v1/users/me` | Bearer | Any active user | Update own `full_name` and/or password (requires `current_password`) |
| `PATCH` | `/api/v1/users/{user_id}` | Bearer | `admin` | Update target user's `role`, `is_active`, or `full_name` (self-deactivation blocked) |

### Courses (`/api/v1/courses`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/courses` | Optional | Public / All | List courses (`?q=&category=&level=&status=`). Non-admins only see `published` courses. |
| `GET` | `/api/v1/courses/my` | Bearer | `instructor`, `admin` | List courses authored by the authenticated user |
| `GET` | `/api/v1/courses/{course_id}` | Optional | Public (`published`), Owner/Admin, or Enrolled (`archived`) | Retrieve course detail with lesson & enrollment counts |
| `POST` | `/api/v1/courses` | Bearer | `instructor`, `admin` | Create a new course (`201 Created`) |
| `PATCH` | `/api/v1/courses/{course_id}` | Bearer | Owning `instructor`, `admin` | Partially update a course |
| `DELETE` | `/api/v1/courses/{course_id}` | Bearer | Owning `instructor`, `admin` | Archive a course (`status="archived"`) |

### Lessons (`/api/v1`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/courses/{course_id}/lessons` | Optional | Public (published lessons of non-draft courses), Owner/Admin (all) | List ordered lessons (`position ASC`) |
| `POST` | `/api/v1/courses/{course_id}/lessons` | Bearer | Owning `instructor`, `admin` | Add a lesson to a course (`201 Created`; auto-increments `position` if omitted) |
| `GET` | `/api/v1/lessons/{lesson_id}` | Bearer | Enrolled `student`, Owning `instructor`, `admin` | Get full lesson content & media links |
| `PATCH` | `/api/v1/lessons/{lesson_id}` | Bearer | Owning `instructor`, `admin` | Partially update a lesson |
| `DELETE` | `/api/v1/lessons/{lesson_id}` | Bearer | Owning `instructor`, `admin` | Permanently delete a lesson (`204 No Content`) |

### Enrollments (`/api/v1/enrollments`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `POST` | `/api/v1/enrollments` | Bearer | Any active user | Enroll current user in a `published` course (`201 Created`) |
| `GET` | `/api/v1/enrollments/me` | Bearer | Any active user | List current user's enrollments with course metadata & progress |
| `GET` | `/api/v1/enrollments/course/{course_id}` | Bearer | Owning `instructor`, `admin` | List all students enrolled in a course |

### Learning Progress (`/api/v1/progress`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `POST` | `/api/v1/progress/lessons/{lesson_id}/complete` | Bearer | Enrolled `student`, Owning `instructor`, `admin` | Mark a lesson as completed (idempotent) |
| `GET` | `/api/v1/progress/courses/{course_id}` | Bearer | Any active user | Get current user's completion percentage and completed lesson IDs for a course |
| `GET` | `/api/v1/progress/me` | Bearer | Any active user | Get overall enrolled progress summary and average quiz score |

### Quizzes (`/api/v1/quizzes`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/quizzes/my-attempts` | Bearer | Any active user | List all quiz attempts submitted by the current user |
| `GET` | `/api/v1/quizzes/course/{course_id}` | Bearer | Enrolled `student`, Owning `instructor`, `admin` | List quizzes attached to a course |
| `POST` | `/api/v1/quizzes` | Bearer | `instructor`, `admin` (course owner or admin) | Create a quiz with 1–50 multiple-choice questions (`201 Created`) |
| `GET` | `/api/v1/quizzes/{quiz_id}` | Bearer | Enrolled `student`, Owning `instructor`, `admin` | Get quiz questions (`correct_answer` & `explanation` hidden from students) |
| `POST` | `/api/v1/quizzes/{quiz_id}/submit` | Bearer | Enrolled `student`, Owning `instructor`, `admin` | Submit answers, auto-grade, and persist `QuizAttempt` + `QuizAnswer` records |
| `GET` | `/api/v1/quizzes/{quiz_id}/results` | Bearer | Enrolled `student` (own attempts), Owning `instructor` / `admin` (all attempts) | View graded quiz attempt results |

### AI Services (`/api/v1/ai`)

All `/ai/*` endpoints enforce `ai_rate_limiter` per user (`AI_RATE_LIMIT_MAX_REQUESTS` per `AI_RATE_LIMIT_WINDOW_SECONDS`).

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `POST` | `/api/v1/ai/summarize` | Bearer | Any active user (with lesson access if `lesson_id` is supplied) | Generate structured JSON summary for a lesson or provided text |
| `POST` | `/api/v1/ai/generate-quiz` | Bearer | `instructor`, `admin` | Generate 1–15 validated multiple-choice questions for instructor review |
| `POST` | `/api/v1/ai/analyze-answer` | Bearer | Any active user | Evaluate an open-ended answer against a reference answer & criteria |
| `POST` | `/api/v1/ai/tutor` | Bearer | Any active user (with lesson access if `lesson_id` is supplied) | Ask the AI Learning Assistant a context-grounded question |
| `GET` | `/api/v1/ai/usage` | Bearer | Any active user (`admin` sees all; others see own) | List recent AI usage log entries (`?limit=100`, max `500`) |

### Analytics (`/api/v1/analytics`)

| Method | Path | Auth | Allowed Roles | Description |
|---|---|---|---|---|
| `GET` | `/api/v1/analytics/system` | Bearer | `admin` | Platform-wide user, course, enrollment, quiz, and AI usage metrics |
| `GET` | `/api/v1/analytics/instructor` | Bearer | `instructor`, `admin` | Course, enrollment, lesson, and quiz metrics scoped to the current instructor |

---

## 3. Example Payloads

### Register & Login

**Request — `POST /api/v1/auth/register`**
```json
{
  "full_name": "Ahmet Kaya",
  "email": "ahmet@lms.local",
  "password": "StrongPassword123!"
}
```

**Response — `201 Created`**
```json
{
  "id": 4,
  "full_name": "Ahmet Kaya",
  "email": "ahmet@lms.local",
  "role": "student",
  "is_active": true,
  "created_at": "2026-12-20T10:00:00Z",
  "updated_at": "2026-12-20T10:00:00Z"
}
```

**Request — `POST /api/v1/auth/login`**
```json
{
  "email": "student@lms.local",
  "password": "Student123!"
}
```

**Response — `200 OK`**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in_minutes": 30,
  "user": {
    "id": 3,
    "full_name": "Mehmet Demir",
    "email": "student@lms.local",
    "role": "student",
    "is_active": true,
    "created_at": "2026-12-20T09:00:00Z",
    "updated_at": "2026-12-20T09:00:00Z"
  }
}
```

---

### Create Course & Enroll

**Request — `POST /api/v1/courses`** *(Instructor / Admin)*
```json
{
  "title": "Python ile Veri Bilimi",
  "description": "Pandas, NumPy ve veri görselleştirme temelleri.",
  "category": "Veri Bilimi",
  "level": "beginner",
  "thumbnail_url": "https://example.com/thumb.png",
  "status": "published"
}
```

**Request — `POST /api/v1/enrollments`**
```json
{
  "course_id": 1
}
```

---

### Create & Submit Quiz

**Request — `POST /api/v1/quizzes`** *(Owning Instructor / Admin)*
```json
{
  "course_id": 1,
  "lesson_id": 2,
  "title": "Python Listeler Quizi",
  "is_ai_generated": true,
  "questions": [
    {
      "question_text": "Python'da liste hangi sembolle tanımlanır?",
      "question_type": "multiple_choice",
      "options": ["{}", "[]", "()", "<>"],
      "correct_answer": 1,
      "explanation": "Listeler köşeli parantez [] ile tanımlanır.",
      "points": 10.0
    }
  ]
}
```

**Request — `POST /api/v1/quizzes/1/submit`**
```json
{
  "answers": [
    {
      "question_id": 1,
      "selected_option": 1
    }
  ]
}
```

**Response — `200 OK`**
```json
{
  "id": 1,
  "quiz_id": 1,
  "quiz_title": "Python Listeler Quizi",
  "course_id": 1,
  "user_id": 3,
  "user_name": "Mehmet Demir",
  "score": 10.0,
  "max_score": 10.0,
  "percentage": 100.0,
  "started_at": "2026-12-20T10:15:00Z",
  "completed_at": "2026-12-20T10:15:00Z",
  "answers": [
    {
      "question_id": 1,
      "question_text": "Python'da liste hangi sembolle tanımlanır?",
      "options": ["{}", "[]", "()", "<>"],
      "student_answer": 1,
      "correct_answer": 1,
      "is_correct": true,
      "earned_points": 10.0,
      "max_points": 10.0,
      "explanation": "Listeler köşeli parantez [] ile tanımlanır.",
      "ai_feedback": null
    }
  ]
}
```

---

### AI Endpoints

**Request — `POST /api/v1/ai/summarize`**
```json
{
  "lesson_id": 1,
  "length": "medium",
  "level": "beginner",
  "language": "tr",
  "provider": "gemini"
}
```

**Response — `200 OK`**
```json
{
  "summary": {
    "short_summary": "Python değişkenleri verileri bellekte dinamik tiplerle saklar.",
    "key_concepts": ["int", "float", "str", "bool", "type hints"],
    "important_points": ["Tür belirtmek zorunlu değildir ancak okunabilirliği artırır."],
    "learning_outcomes": ["Temel Python veri tiplerini tanıyabilme."]
  },
  "provider": "gemini",
  "model_name": "gemini-2.5-flash",
  "disclaimer": "Bu özet yapay zeka tarafından oluşturulmuştur ve orijinal dersin yerine geçmez."
}
```

**Request — `POST /api/v1/ai/generate-quiz`** *(Instructor / Admin)*
```json
{
  "lesson_id": 2,
  "num_questions": 3,
  "difficulty": "easy",
  "language": "tr"
}
```

**Request — `POST /api/v1/ai/analyze-answer`**
```json
{
  "question": "for ve while döngüleri arasındaki temel fark nedir?",
  "reference_answer": "for bir koleksiyon üzerinde yineler; while koşul doğru olduğu sürece çalışır.",
  "student_answer": "for listelerde gezinir, while ise koşul sağlandıkça devam eder.",
  "criteria": "Her iki döngünün kullanım amacını doğru ayırt etme",
  "language": "tr"
}
```

**Request — `POST /api/v1/ai/tutor`**
```json
{
  "question": "Sözlüklerde anahtar-değer erişimi nasıl yapılır?",
  "lesson_id": 2,
  "level": "beginner",
  "language": "tr"
}
```
