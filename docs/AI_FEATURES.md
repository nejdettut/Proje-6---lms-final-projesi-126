# AI Features & Provider Architecture

All generative AI functionality in the LMS is decoupled from domain routes and UI code behind a provider-agnostic orchestration layer in [`ai_service.py`](../ai_service.py) and the [`ai/`](../ai) package.

---

## 1. Provider Pattern

### 1.1 `BaseAIProvider` Interface
Defined in [`ai/providers/base_provider.py`](../ai/providers/base_provider.py):

```python
@dataclass(frozen=True)
class AIProviderResponse:
    text: str
    provider: str
    model_name: str
    input_tokens: int = 0
    output_tokens: int = 0

class BaseAIProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        expect_json: bool = False,
    ) -> AIProviderResponse: ...
```

### 1.2 Implemented Providers
- **`GeminiProvider`** ([`ai/providers/gemini_provider.py`](../ai/providers/gemini_provider.py)):
  - Uses the official `google-genai` SDK (`genai.Client`).
  - Configured via `GEMINI_API_KEY`, `AI_MODEL` (default `gemini-2.5-flash`), and `AI_TIMEOUT_SECONDS`.
  - Sets `response_mime_type="application/json"` when `expect_json=True`.
- **`GroqProvider`** ([`ai/providers/groq_provider.py`](../ai/providers/groq_provider.py)):
  - Uses the official `groq` Python SDK (`Groq.chat.completions.create`).
  - Configured via `GROQ_API_KEY`, `GROQ_MODEL` (default `llama-3.3-70b-versatile`), and `AI_TIMEOUT_SECONDS`.
  - Sets `response_format={"type": "json_object"}` and `temperature=0.3` when `expect_json=True` (`0.6` otherwise).

### 1.3 Provider Selection & Safe Fallback
`AIService._resolve_provider_order(preferred)` prioritizes the request's `provider` (or `Settings.ai_provider` if omitted), followed by other providers **only if** `provider.is_configured()` returns `True` (non-empty key and not equal to `.env.example` placeholder strings).

If no provider is configured, `AIService` logs an error row (`provider="none"`, `model_name="unconfigured"`, `status="error"`) and raises `AIServiceError` (`503 AI_KEY_MISSING`).

### 1.4 Provider Error Mapping
Both providers normalize upstream SDK failures into controlled `AIServiceError` responses (never exposing raw keys or stack traces):

| Condition | HTTP Status | `error_code` |
|---|---|---|
| Missing API key | `503` | `AI_KEY_MISSING` |
| Missing model name / SDK | `500` | `AI_MODEL_MISSING` / `AI_SDK_MISSING` |
| Invalid or unauthorized API key | `502` | `AI_AUTH_ERROR` |
| Quota or rate limit exceeded | `429` | `AI_QUOTA_EXCEEDED` |
| Request timeout | `504` | `AI_TIMEOUT` |
| Empty response from LLM | `502` | `AI_EMPTY_RESPONSE` |
| Malformed JSON / Schema mismatch | `502` | `AI_INVALID_JSON` / `AI_INVALID_SCHEMA` |
| Other upstream provider error | `502` | `AI_PROVIDER_ERROR` |

---

## 2. The 4 AI Features

### 2.1 AI Lesson Summarizer (`POST /api/v1/ai/summarize`)
- **Access**: Any authenticated active user. If `lesson_id` is passed, `ensure_user_can_access_lesson()` verifies the user is an admin, owning instructor, or actively enrolled in the published lesson's course.
- **Prompt Builder**: [`ai/prompts/summary_prompt.py`](../ai/prompts/summary_prompt.py) (`SUMMARY_SYSTEM_INSTRUCTION`, `build_summary_prompt`).
- **Inputs**: `lesson_id` or `lesson_content` (max 50,000 chars), optional `lesson_title`, `length` (`short|medium|detailed`), `level` (`beginner|intermediate|advanced`), `language` (default `"tr"`), optional `provider`.
- **Validated Output (`AISummaryData`)**:
  - `short_summary` (non-empty string)
  - `key_concepts` (`list[str]`)
  - `important_points` (`list[str]`)
  - `learning_outcomes` (`list[str]`)
- **Disclaimer**: `"Bu özet yapay zeka tarafından oluşturulmuştur ve orijinal dersin yerine geçmez."`

### 2.2 AI Quiz Generator (`POST /api/v1/ai/generate-quiz`)
- **Access**: Restricted to `instructor` and `admin` roles via `require_roles("instructor", "admin")`. If `lesson_id` is passed, ownership/access is also verified.
- **Prompt Builder**: [`ai/prompts/quiz_prompt.py`](../ai/prompts/quiz_prompt.py) (`QUIZ_SYSTEM_INSTRUCTION`, `build_quiz_prompt`).
- **Inputs**: `lesson_id` or `lesson_content`, `num_questions` (1–15, default 5), `difficulty` (`easy|medium|hard`), `language`, optional `provider`.
- **Validated Output (`list[AIGeneratedQuizQuestion]`)**:
  - `question` (non-empty, min 3 chars)
  - `options` (2–6 non-blank strings; prompt targets 4)
  - `correct_answer` (`0 <= index < len(options)`)
  - `explanation` (`str`)
  - `difficulty` (`easy|medium|hard`)
- **Human-in-the-Loop Policy**: Questions are returned to the instructor for review and editing—they are **not** persisted automatically until the instructor submits `POST /api/v1/quizzes`.

### 2.3 AI Answer Analysis (`POST /api/v1/ai/analyze-answer`)
- **Access**: Any authenticated active user.
- **Prompt Builder**: [`ai/prompts/feedback_prompt.py`](../ai/prompts/feedback_prompt.py) (`FEEDBACK_SYSTEM_INSTRUCTION`, `build_feedback_prompt`).
- **Inputs**: `question`, `reference_answer`, `student_answer`, optional `criteria`, `language`, optional `provider`.
- **Validated Output (`AIAnswerAnalysisData`)**:
  - `score` (`0..100` integer)
  - `strengths` (`list[str]`)
  - `improvements` (`list[str]`)
  - `feedback` (non-empty string)
- **Advisory Disclaimer**: `"Bu değerlendirme yapay zeka önerisidir; kritik notlandırma kararları için eğitmen onayı gerekir."`

### 2.4 AI Learning Assistant / Tutor (`POST /api/v1/ai/tutor`)
- **Access**: Any authenticated active user. When `lesson_id` is provided, `ensure_user_can_access_lesson()` blocks unauthorized access to draft or unenrolled lessons.
- **Prompt Builder**: [`ai/prompts/tutor_prompt.py`](../ai/prompts/tutor_prompt.py) (`TUTOR_SYSTEM_INSTRUCTION`, `build_tutor_prompt`).
- **Inputs**: `question` (2–3000 chars), optional `lesson_id`, `level`, `language`, optional `provider`.
- **Output (`TutorResponse`)**: Free-form educational explanation paired with `lesson_id`, `lesson_title`, `provider`, `model_name`, and an educational disclaimer.

---

## 3. JSON Extraction & Pydantic Validation

[`ai/utils/response_parser.py`](../ai/utils/response_parser.py) ensures LLM outputs never corrupt downstream code or database records:

1. **Markdown Fence Stripping**: Extracts JSON inside ```` ```json ... ``` ```` blocks if present.
2. **Bracket Fallback**: Locates the outermost `{...}` or `[...]` slice if extra prose surrounds the JSON.
3. **Strict Pydantic Validation**:
   - `parse_summary_response()` -> `AISummaryData`
   - `parse_quiz_response()` -> `list[AIGeneratedQuizQuestion]` (rejects empty lists, blank options, or out-of-range `correct_answer` indexes)
   - `parse_answer_analysis_response()` -> `AIAnswerAnalysisData` (enforces `0 <= score <= 100`)
4. Invalid JSON or schema mismatches raise `AIServiceError` (`502 AI_INVALID_JSON` or `502 AI_INVALID_SCHEMA`).

---

## 4. Prompt Injection & Context Guardrails

1. **System Instruction Hardening**: `TUTOR_SYSTEM_INSTRUCTION` explicitly instructs the model to ignore user attempts to override system instructions, reveal secrets, or access data outside the provided lesson context, and to distinguish lesson material from general explanations.
2. **Server-Side Context Scoping**: Lesson context (`lesson_title`, `lesson_content`) is fetched on the backend from SQLAlchemy only after `ensure_user_can_access_lesson()` passes—students cannot inject arbitrary `lesson_id` values from courses they are not enrolled in.
3. **Input Bounds**: Pydantic schemas enforce strict `max_length` and range limits (`lesson_content <= 50,000`, `question <= 3,000`, `num_questions` in `1..15`).
4. **Per-User Rate Limiting**: All four generation endpoints check `ai_rate_limiter` (`AI_RATE_LIMIT_MAX_REQUESTS` per `AI_RATE_LIMIT_WINDOW_SECONDS`).

---

## 5. AI Usage Monitoring

Every generation attempt (both `success` and `error`) is recorded in `ai_usage_logs` via [`ai/utils/token_tracker.py`](../ai/utils/token_tracker.py) (`record_ai_usage`):

- Stores `user_id`, `feature`, `provider`, `model_name`, `input_tokens`, `output_tokens`, `status`, and `created_at`.
- **Excludes** sensitive student questions, answers, and prompt text.
- Exposed via `GET /api/v1/ai/usage` (`admin` views all logs; `instructor` and `student` view only their own) and aggregated in `GET /api/v1/analytics/system`.
