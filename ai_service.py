"""Root AI service facade orchestrating Gemini & Groq providers, prompts, parsing, and usage logs.

Preserved at project root as required by LMS_AI_MASTER_PLAN.md.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from ai.prompts.feedback_prompt import (
    FEEDBACK_SYSTEM_INSTRUCTION,
    build_feedback_prompt,
)
from ai.prompts.quiz_prompt import QUIZ_SYSTEM_INSTRUCTION, build_quiz_prompt
from ai.prompts.summary_prompt import (
    SUMMARY_SYSTEM_INSTRUCTION,
    build_summary_prompt,
)
from ai.prompts.tutor_prompt import TUTOR_SYSTEM_INSTRUCTION, build_tutor_prompt
from ai.providers.base_provider import AIProviderResponse, BaseAIProvider
from ai.providers.gemini_provider import GeminiProvider
from ai.providers.groq_provider import GroqProvider
from ai.providers.vercel_gateway_provider import VercelGatewayProvider
from ai.utils.response_parser import (
    parse_answer_analysis_response,
    parse_quiz_response,
    parse_summary_response,
)
from ai.utils.token_tracker import record_ai_usage
from backend.core.config import Settings, get_settings
from backend.core.exceptions import AIServiceError
from backend.schemas.ai import (
    AIAnswerAnalysisData,
    AIGeneratedQuizQuestion,
    AISummaryData,
)


class AIService:
    """Provider-agnostic AI orchestration layer for the LMS."""

    def __init__(
        self,
        settings: Settings | None = None,
        providers: dict[str, BaseAIProvider] | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        if providers is not None:
            self.providers = providers
        else:
            self.providers = {
                "gemini": GeminiProvider(
                    api_key=self.settings.gemini_api_key,
                    model_name=self.settings.ai_model,
                    timeout_seconds=self.settings.ai_timeout_seconds,
                ),
                "groq": GroqProvider(
                    api_key=self.settings.groq_api_key,
                    model_name=self.settings.groq_model,
                    timeout_seconds=self.settings.ai_timeout_seconds,
                ),                # Anahtarsız: Vercel'de OIDC ile Vercel AI Gateway (son sırada yedek).
                "vercel": VercelGatewayProvider(
                    timeout_seconds=self.settings.ai_timeout_seconds,
                ),
            }

    def _resolve_provider_order(self, preferred: str | None = None) -> list[BaseAIProvider]:
        primary_name = (preferred or self.settings.ai_provider or "gemini").strip().lower()
        ordered_names: list[str] = []
        if primary_name in self.providers:
            ordered_names.append(primary_name)
        for name in self.providers:
            if name not in ordered_names:
                ordered_names.append(name)

        # Fallback only includes providers that are actually configured
        primary = self.providers.get(primary_name)
        candidates: list[BaseAIProvider] = []
        if primary is not None and primary.is_configured():
            candidates.append(primary)
        for name in ordered_names:
            prov = self.providers[name]
            if prov not in candidates and prov.is_configured():
                candidates.append(prov)
        return candidates

    def _execute_generation(
        self,
        *,
        db: Session,
        user_id: int,
        feature: str,
        prompt: str,
        system_instruction: str,
        expect_json: bool = False,
        preferred_provider: str | None = None,
    ) -> AIProviderResponse:
        candidates = self._resolve_provider_order(preferred_provider)
        if not candidates:
            record_ai_usage(
                db,
                user_id=user_id,
                feature=feature,
                provider=(preferred_provider or self.settings.ai_provider or "none"),
                model_name="unconfigured",
                status="error",
            )
            raise AIServiceError(
                "Yapay zeka servisi yapılandırılmamış. GEMINI_API_KEY veya GROQ_API_KEY tanımlayın "
                "ya da uygulamayı Vercel'de çalıştırın (Vercel AI Gateway).",
                status_code=503,
                error_code="AI_KEY_MISSING",
            )

        last_error: AIServiceError | None = None
        for provider in candidates:
            try:
                response = provider.generate(
                    prompt,
                    system_instruction=system_instruction,
                    expect_json=expect_json,
                )
                record_ai_usage(
                    db,
                    user_id=user_id,
                    feature=feature,
                    provider=response.provider,
                    model_name=response.model_name,
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    status="success",
                )
                return response
            except AIServiceError as exc:
                last_error = exc
                record_ai_usage(
                    db,
                    user_id=user_id,
                    feature=feature,
                    provider=provider.provider_name,
                    model_name=getattr(provider, "model_name", "unknown"),
                    status="error",
                )
                continue

        assert last_error is not None
        raise last_error

    def summarize_lesson(
        self,
        *,
        db: Session,
        user_id: int,
        lesson_title: str,
        lesson_content: str,
        length: str = "medium",
        level: str = "beginner",
        language: str = "tr",
        preferred_provider: str | None = None,
    ) -> tuple[AISummaryData, AIProviderResponse]:
        prompt = build_summary_prompt(
            lesson_title=lesson_title,
            lesson_content=lesson_content,
            length=length,
            level=level,
            language=language,
        )
        raw = self._execute_generation(
            db=db,
            user_id=user_id,
            feature="summarize",
            prompt=prompt,
            system_instruction=SUMMARY_SYSTEM_INSTRUCTION,
            expect_json=True,
            preferred_provider=preferred_provider,
        )
        parsed = parse_summary_response(raw.text)
        return parsed, raw

    def generate_quiz(
        self,
        *,
        db: Session,
        user_id: int,
        lesson_content: str,
        num_questions: int = 5,
        difficulty: str = "medium",
        language: str = "tr",
        preferred_provider: str | None = None,
    ) -> tuple[list[AIGeneratedQuizQuestion], AIProviderResponse]:
        prompt = build_quiz_prompt(
            lesson_content=lesson_content,
            num_questions=num_questions,
            difficulty=difficulty,
            language=language,
        )
        raw = self._execute_generation(
            db=db,
            user_id=user_id,
            feature="generate_quiz",
            prompt=prompt,
            system_instruction=QUIZ_SYSTEM_INSTRUCTION,
            expect_json=True,
            preferred_provider=preferred_provider,
        )
        questions = parse_quiz_response(raw.text)
        return questions[:num_questions], raw

    def analyze_answer(
        self,
        *,
        db: Session,
        user_id: int,
        question: str,
        reference_answer: str,
        student_answer: str,
        criteria: str = "",
        language: str = "tr",
        preferred_provider: str | None = None,
    ) -> tuple[AIAnswerAnalysisData, AIProviderResponse]:
        prompt = build_feedback_prompt(
            question=question,
            reference_answer=reference_answer,
            student_answer=student_answer,
            criteria=criteria,
            language=language,
        )
        raw = self._execute_generation(
            db=db,
            user_id=user_id,
            feature="analyze_answer",
            prompt=prompt,
            system_instruction=FEEDBACK_SYSTEM_INSTRUCTION,
            expect_json=True,
            preferred_provider=preferred_provider,
        )
        parsed = parse_answer_analysis_response(raw.text)
        return parsed, raw

    def ask_tutor(
        self,
        *,
        db: Session,
        user_id: int,
        question: str,
        lesson_title: str | None = None,
        lesson_content: str | None = None,
        level: str = "beginner",
        language: str = "tr",
        preferred_provider: str | None = None,
    ) -> AIProviderResponse:
        prompt = build_tutor_prompt(
            question=question,
            lesson_title=lesson_title,
            lesson_content=lesson_content,
            level=level,
            language=language,
        )
        return self._execute_generation(
            db=db,
            user_id=user_id,
            feature="tutor",
            prompt=prompt,
            system_instruction=TUTOR_SYSTEM_INSTRUCTION,
            expect_json=False,
            preferred_provider=preferred_provider,
        )


def get_ai_service() -> AIService:
    """FastAPI dependency returning an AIService configured from Settings."""
    return AIService()
