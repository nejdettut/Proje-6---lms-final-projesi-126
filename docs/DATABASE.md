# Database Design & Schema Reference

The AI-Powered LMS uses **SQLAlchemy 2.x** ORM models defined in [`models.py`](../models.py) and engine/session configuration in [`database.py`](../database.py). SQLite (`lms.db`) is configured as the default local database, while the schema and engine configuration are intentionally portable to **PostgreSQL**.

---

## 1. Entity-Relationship Overview

```text
+-------------+       1:N       +-------------+       1:N       +-------------+
|    users    |---------------->|   courses   |---------------->|   lessons   |
+-------------+                 +-------------+                 +-------------+
   |   |   |                       |       |                       |       |
   |   |   | 1:N                   | 1:N   | 1:N                   | 1:N   | 1:N
   |   |   +--> ai_usage_logs      v       v                       v       v
   |   |                     enrollments  quizzes             lesson_progress
   |   |                                     |
   |   +-------------------------------------+ (created_by)
   |                                         | 1:N
   |   1:N                                   v
   +--> quiz_attempts <----------------> questions
              |                              |
              | 1:N                     1:N  |
              +-------> quiz_answers <-------+
```

### Foreign Key & Cascade Behavior
- For SQLite connections, [`database.py`](../database.py) attaches a `connect` event listener that executes `PRAGMA foreign_keys=ON` so `ON DELETE CASCADE` and `ON DELETE SET NULL` constraints are enforced identically to PostgreSQL.
- Timestamps use timezone-aware UTC `DateTime(timezone=True)` columns populated by `utc_now()`.

---

## 2. Table Definitions (10 Tables)

### 2.1 `users`
Stores all platform accounts (`admin`, `instructor`, `student`).

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Auto-increment ID |
| `full_name` | `String(120)` | `NOT NULL` | Display name |
| `email` | `String(255)` | `UNIQUE`, indexed, `NOT NULL` | Normalized lowercase email |
| `password_hash` | `String(255)` | `NOT NULL` | Argon2id hash (never plain text) |
| `role` | `String(20)` | `NOT NULL`, default `"student"` | `admin`, `instructor`, or `student` |
| `is_active` | `Boolean` | `NOT NULL`, default `True` | Soft account suspension flag |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Account creation timestamp |
| `updated_at` | `DateTime(timezone=True)` | `NOT NULL`, `onupdate=utc_now` | Last profile/status update |

**Rules**:
- Public registration (`POST /api/v1/auth/register`) always sets `role = "student"`.
- Self-registration cannot select `admin` or `instructor`.

---

### 2.2 `courses`
Courses authored by instructors (or admins).

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Course ID |
| `title` | `String(200)` | `NOT NULL`, indexed | Course title |
| `description` | `Text` | `NOT NULL`, default `""` | Detailed description |
| `category` | `String(100)` | `NOT NULL`, indexed, default `"General"` | Subject category |
| `level` | `String(50)` | `NOT NULL`, default `"beginner"` | `beginner`, `intermediate`, `advanced` |
| `instructor_id` | `Integer` | `FK -> users.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Owning instructor |
| `thumbnail_url` | `String(500)` | `NULLABLE` | Optional cover image URL |
| `status` | `String(20)` | `NOT NULL`, indexed, default `"draft"` | `draft`, `published`, or `archived` |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Creation timestamp |
| `updated_at` | `DateTime(timezone=True)` | `NOT NULL`, `onupdate=utc_now` | Update timestamp |

---

### 2.3 `lessons`
Ordered instructional units within a course.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Lesson ID |
| `course_id` | `Integer` | `FK -> courses.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Parent course |
| `title` | `String(200)` | `NOT NULL` | Lesson title |
| `content` | `Text` | `NOT NULL`, default `""` | Markdown / text content |
| `video_url` | `String(500)` | `NULLABLE` | Optional video link |
| `document_url` | `String(500)` | `NULLABLE` | Optional document link |
| `position` | `Integer` | `NOT NULL`, default `1` | Display order (`Lesson.position`) |
| `is_published` | `Boolean` | `NOT NULL`, default `True` | Visibility & progress denominator flag |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Creation timestamp |
| `updated_at` | `DateTime(timezone=True)` | `NOT NULL`, `onupdate=utc_now` | Update timestamp |

---

### 2.4 `enrollments`
Tracks student enrollments in courses.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Enrollment ID |
| `user_id` | `Integer` | `FK -> users.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Enrolled user |
| `course_id` | `Integer` | `FK -> courses.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Target course |
| `enrolled_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Enrollment timestamp |
| `status` | `String(20)` | `NOT NULL`, default `"active"` | Enrollment state |

**Unique Constraint**: `uq_enrollment_user_course` on `(user_id, course_id)` prevents duplicate enrollments. Only `published` courses accept new enrollments.

---

### 2.5 `lesson_progress`
Records completion status per user and lesson.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Progress row ID |
| `user_id` | `Integer` | `FK -> users.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Student user |
| `lesson_id` | `Integer` | `FK -> lessons.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Completed lesson |
| `is_completed` | `Boolean` | `NOT NULL`, default `False` | Completion boolean |
| `completed_at` | `DateTime(timezone=True)` | `NULLABLE` | Timestamp of first completion |

**Unique Constraint**: `uq_progress_user_lesson` on `(user_id, lesson_id)` ensures one progress record per user per lesson.

---

### 2.6 `quizzes`
Assessments attached to a course and optionally a specific lesson.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Quiz ID |
| `course_id` | `Integer` | `FK -> courses.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Parent course |
| `lesson_id` | `Integer` | `FK -> lessons.id (ON DELETE SET NULL)`, `NULLABLE`, indexed | Optional linked lesson |
| `title` | `String(200)` | `NOT NULL` | Quiz title |
| `created_by` | `Integer` | `FK -> users.id (ON DELETE CASCADE)`, `NOT NULL` | Author user ID |
| `is_ai_generated` | `Boolean` | `NOT NULL`, default `False` | Indicates AI-assisted creation |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Creation timestamp |

---

### 2.7 `questions`
Individual questions belonging to a quiz.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Question ID |
| `quiz_id` | `Integer` | `FK -> quizzes.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Parent quiz |
| `question_text` | `Text` | `NOT NULL` | Question prompt |
| `question_type` | `String(30)` | `NOT NULL`, default `"multiple_choice"` | Currently `"multiple_choice"` |
| `options_json` | `Text` | `NOT NULL`, default `"[]"` | JSON-serialized list of choices |
| `correct_answer` | `String(255)` | `NOT NULL` | 0-based index of correct option (stored as string) |
| `explanation` | `Text` | `NOT NULL`, default `""` | Rationale shown after submission |
| `points` | `Float` | `NOT NULL`, default `1.0` | Question weight (`> 0`, `<= 100`) |

---

### 2.8 `quiz_attempts`
Tracks a user's attempt and score on a quiz.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Attempt ID |
| `quiz_id` | `Integer` | `FK -> quizzes.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Taken quiz |
| `user_id` | `Integer` | `FK -> users.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Student user |
| `score` | `Float` | `NOT NULL`, default `0.0` | Earned points |
| `max_score` | `Float` | `NOT NULL`, default `0.0` | Total possible points |
| `started_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Start timestamp |
| `completed_at` | `DateTime(timezone=True)` | `NULLABLE` | Completion timestamp |

---

### 2.9 `quiz_answers`
Stores each question's submitted answer and grading outcome within an attempt.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Answer row ID |
| `attempt_id` | `Integer` | `FK -> quiz_attempts.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Parent attempt |
| `question_id` | `Integer` | `FK -> questions.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Answered question |
| `student_answer` | `Text` | `NOT NULL`, default `""` | Selected option index |
| `is_correct` | `Boolean` | `NOT NULL`, default `False` | Auto-graded correctness |
| `earned_points` | `Float` | `NOT NULL`, default `0.0` | Points earned (`question.points` or `0.0`) |
| `ai_feedback` | `Text` | `NULLABLE` | Optional AI feedback text |

---

### 2.10 `ai_usage_logs`
Metadata audit log for all AI invocations.

| Column | Type | Constraints / Default | Notes |
|---|---|---|---|
| `id` | `Integer` | `PRIMARY KEY`, indexed | Log entry ID |
| `user_id` | `Integer` | `FK -> users.id (ON DELETE CASCADE)`, `NOT NULL`, indexed | Requesting user |
| `feature` | `String(50)` | `NOT NULL`, indexed | `summarize`, `generate_quiz`, `analyze_answer`, `tutor` |
| `provider` | `String(30)` | `NOT NULL` | `gemini`, `groq`, or `none` |
| `model_name` | `String(100)` | `NOT NULL` | Model name or `"unconfigured"` |
| `input_tokens` | `Integer` | `NOT NULL`, default `0` | Prompt token count |
| `output_tokens` | `Integer` | `NOT NULL`, default `0` | Completion token count |
| `status` | `String(20)` | `NOT NULL`, default `"success"` | `success` or `error` |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, default `utc_now` | Event timestamp |

> **Privacy Rule**: Sensitive student prompts, lesson text, and answers are **not** stored in `ai_usage_logs` by default.

---

## 3. Progress Calculation Formula

Implemented in [`backend/services/progress_service.py`](../backend/services/progress_service.py):

### Per-Course Progress
Only **published** lessons (`Lesson.is_published == True`) are counted in the denominator:

```text
Progress (%) = round((Completed Published Lessons / Total Published Lessons) * 100.0, 2)
```

- If `Total Published Lessons == 0`, progress is `0.0%` (avoids division by zero).
- Draft/unpublished lessons completed earlier are excluded from the published count.

### Overall Learning Summary (`/api/v1/progress/me`)
Across all `active` enrollments for the user:

```text
Overall Progress (%) = round((Sum of Completed Published Lessons / Sum of Total Published Lessons) * 100.0, 2)
```

And average quiz score across attempts where `max_score > 0`:

```text
Average Quiz Score (%) = round(mean((attempt.score / attempt.max_score) * 100.0), 2)
```

---

## 4. PostgreSQL Migration Notes

The codebase is ready for PostgreSQL with minimal configuration changes:

1. **Driver Installation**: Add `psycopg[binary]` (or `psycopg2-binary`) to `requirements.txt`.
2. **Connection URL**: Set `DATABASE_URL` in your production environment:
   ```env
   DATABASE_URL=postgresql+psycopg://user:password@host:5432/lms_db
   ```
3. **Engine Compatibility**: [`database.py`](../database.py) already guards `check_same_thread` and `PRAGMA foreign_keys=ON` behind `if DATABASE_URL.startswith("sqlite")`, and enables `pool_pre_ping=True` for resilient PostgreSQL connection pooling.
4. **Timezone-Aware Columns**: All `DateTime` columns specify `DateTime(timezone=True)`, mapping cleanly to PostgreSQL `TIMESTAMPTZ`.
5. **Schema Migrations**: For zero-downtime schema evolution in production, introduce **Alembic** alongside `Base.metadata` rather than relying solely on `Base.metadata.create_all()`.
