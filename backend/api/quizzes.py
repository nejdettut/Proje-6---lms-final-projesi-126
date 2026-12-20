"""Quiz management and grading API routes (/api/v1/quizzes)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.quiz import (
    QuizAttemptResponse,
    QuizCreateRequest,
    QuizDetailResponse,
    QuizSubmitRequest,
    QuizSummaryResponse,
)
from backend.services import quiz_service
from database import get_db
from models import User

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


@router.get(
    "/my-attempts",
    response_model=list[QuizAttemptResponse],
    summary="List all quiz attempts for the current user",
)
def my_attempts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[QuizAttemptResponse]:
    return quiz_service.list_my_attempts(db, current_user)


@router.get(
    "/course/{course_id}",
    response_model=list[QuizSummaryResponse],
    summary="List quizzes available for a course",
)
def course_quizzes(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[QuizSummaryResponse]:
    return quiz_service.list_course_quizzes(db, course_id, current_user)


@router.post(
    "",
    response_model=QuizDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new quiz with questions (Owning Instructor or Admin)",
)
def create_quiz(
    payload: QuizCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> QuizDetailResponse:
    return quiz_service.create_quiz(db, payload, current_user)


@router.get(
    "/{quiz_id}",
    response_model=QuizDetailResponse,
    summary="Get quiz details and questions",
)
def get_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QuizDetailResponse:
    return quiz_service.get_quiz_detail(db, quiz_id, current_user)


@router.post(
    "/{quiz_id}/submit",
    response_model=QuizAttemptResponse,
    summary="Submit quiz answers and receive graded results",
)
def submit_quiz(
    quiz_id: int,
    payload: QuizSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QuizAttemptResponse:
    return quiz_service.submit_quiz(db, quiz_id, payload, current_user)


@router.get(
    "/{quiz_id}/results",
    response_model=list[QuizAttemptResponse],
    summary="Get quiz results (Student sees own attempts; Instructor/Admin see all)",
)
def quiz_results(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[QuizAttemptResponse]:
    return quiz_service.get_quiz_results(db, quiz_id, current_user)
