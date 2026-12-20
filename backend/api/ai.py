"""AI feature API routes (/api/v1/ai)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ai.utils.token_tracker import list_ai_usage
from ai_service import AIService, get_ai_service
from backend.core.dependencies import get_current_user, require_roles
from backend.core.security import ai_rate_limiter
from backend.schemas.ai import (
    AIUsageLogResponse,
    AnalyzeAnswerRequest,
    AnalyzeAnswerResponse,
    GenerateQuizRequest,
    GenerateQuizResponse,
    SummarizeRequest,
    SummarizeResponse,
    TutorRequest,
    TutorResponse,
)
from backend.services.lesson_service import (
    ensure_user_can_access_lesson,
    get_lesson_or_404,
)
from database import get_db
from models import User

router = APIRouter(prefix="/ai", tags=["AI Services"])


@router.post(
    "/summarize",
    response_model=SummarizeResponse,
    summary="Summarize a lesson using the configured AI provider",
)
def summarize_lesson(
    payload: SummarizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ai_svc: AIService = Depends(get_ai_service),
) -> SummarizeResponse:
    ai_rate_limiter.check(f"ai:{current_user.id}")

    title = payload.lesson_title or "Ders İçeriği"
    content = payload.lesson_content or ""
    if payload.lesson_id is not None:
        lesson = get_lesson_or_404(db, payload.lesson_id)
        ensure_user_can_access_lesson(db, lesson, current_user)
        title = lesson.title
        content = lesson.content

    summary, raw = ai_svc.summarize_lesson(
        db=db,
        user_id=current_user.id,
        lesson_title=title,
        lesson_content=content,
        length=payload.length,
        level=payload.level,
        language=payload.language,
        preferred_provider=payload.provider,
    )
    return SummarizeResponse(
        summary=summary,
        provider=raw.provider,
        model_name=raw.model_name,
    )


@router.post(
    "/generate-quiz",
    response_model=GenerateQuizResponse,
    summary="Generate multiple-choice quiz questions with AI (Instructor or Admin)",
)
def generate_quiz(
    payload: GenerateQuizRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
    ai_svc: AIService = Depends(get_ai_service),
) -> GenerateQuizResponse:
    ai_rate_limiter.check(f"ai:{current_user.id}")

    content = payload.lesson_content or ""
    if payload.lesson_id is not None:
        lesson = get_lesson_or_404(db, payload.lesson_id)
        ensure_user_can_access_lesson(db, lesson, current_user)
        content = f"{lesson.title}\n\n{lesson.content}"

    questions, raw = ai_svc.generate_quiz(
        db=db,
        user_id=current_user.id,
        lesson_content=content,
        num_questions=payload.num_questions,
        difficulty=payload.difficulty,
        language=payload.language,
        preferred_provider=payload.provider,
    )
    return GenerateQuizResponse(
        questions=questions,
        provider=raw.provider,
        model_name=raw.model_name,
    )


@router.post(
    "/analyze-answer",
    response_model=AnalyzeAnswerResponse,
    summary="Analyze an open-ended student answer with advisory AI feedback",
)
def analyze_answer(
    payload: AnalyzeAnswerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ai_svc: AIService = Depends(get_ai_service),
) -> AnalyzeAnswerResponse:
    ai_rate_limiter.check(f"ai:{current_user.id}")

    analysis, raw = ai_svc.analyze_answer(
        db=db,
        user_id=current_user.id,
        question=payload.question,
        reference_answer=payload.reference_answer,
        student_answer=payload.student_answer,
        criteria=payload.criteria,
        language=payload.language,
        preferred_provider=payload.provider,
    )
    return AnalyzeAnswerResponse(
        analysis=analysis,
        provider=raw.provider,
        model_name=raw.model_name,
    )


@router.post(
    "/tutor",
    response_model=TutorResponse,
    summary="Ask the AI Learning Assistant a question grounded in an accessible lesson",
)
def ask_tutor(
    payload: TutorRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ai_svc: AIService = Depends(get_ai_service),
) -> TutorResponse:
    ai_rate_limiter.check(f"ai:{current_user.id}")

    lesson_title: str | None = None
    lesson_content: str | None = None
    if payload.lesson_id is not None:
        lesson = get_lesson_or_404(db, payload.lesson_id)
        ensure_user_can_access_lesson(db, lesson, current_user)
        lesson_title = lesson.title
        lesson_content = lesson.content

    raw = ai_svc.ask_tutor(
        db=db,
        user_id=current_user.id,
        question=payload.question,
        lesson_title=lesson_title,
        lesson_content=lesson_content,
        level=payload.level,
        language=payload.language,
        preferred_provider=payload.provider,
    )
    return TutorResponse(
        answer=raw.text,
        lesson_id=payload.lesson_id,
        lesson_title=lesson_title,
        provider=raw.provider,
        model_name=raw.model_name,
    )


@router.get(
    "/usage",
    response_model=list[AIUsageLogResponse],
    summary="View AI usage logs (Admin sees all; other users see their own)",
)
def get_usage(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AIUsageLogResponse]:
    scope_user_id = None if current_user.role == "admin" else current_user.id
    logs = list_ai_usage(db, user_id=scope_user_id, limit=limit)
    return [AIUsageLogResponse.model_validate(item) for item in logs]
