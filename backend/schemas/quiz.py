"""Pydantic schemas for quizzes, questions, submissions, and attempt results."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

QuestionType = Literal["multiple_choice"]


class QuestionCreateRequest(BaseModel):
    """Schema for creating a multiple-choice quiz question."""

    question_text: str = Field(..., min_length=3, max_length=2000)
    question_type: QuestionType = "multiple_choice"
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_answer: int = Field(..., ge=0)
    explanation: str = Field(default="", max_length=2000)
    points: float = Field(default=1.0, gt=0, le=100)

    @model_validator(mode="after")
    def _validate_options(self) -> QuestionCreateRequest:
        if any(not opt.strip() for opt in self.options):
            raise ValueError("Question options cannot be blank.")
        if self.correct_answer >= len(self.options):
            raise ValueError("correct_answer index must be within options range.")
        return self


class QuizCreateRequest(BaseModel):
    """Schema for creating a quiz attached to a course (and optional lesson)."""

    course_id: int = Field(..., ge=1)
    lesson_id: Optional[int] = Field(default=None, ge=1)
    title: str = Field(..., min_length=3, max_length=200)
    is_ai_generated: bool = False
    questions: list[QuestionCreateRequest] = Field(..., min_length=1, max_length=50)


class QuestionPublicResponse(BaseModel):
    """Question view returned to quiz takers (correct_answer hidden for students)."""

    id: int
    question_text: str
    question_type: str
    options: list[str]
    points: float
    correct_answer: Optional[int] = None
    explanation: Optional[str] = None


class QuizSummaryResponse(BaseModel):
    """Compact quiz metadata for listings."""

    id: int
    course_id: int
    lesson_id: Optional[int] = None
    title: str
    created_by: int
    is_ai_generated: bool
    question_count: int = 0
    created_at: datetime


class QuizDetailResponse(QuizSummaryResponse):
    """Full quiz payload including questions."""

    questions: list[QuestionPublicResponse]


class QuizAnswerSubmission(BaseModel):
    """Single answer submitted by a student."""

    question_id: int = Field(..., ge=1)
    selected_option: int = Field(..., ge=0)


class QuizSubmitRequest(BaseModel):
    """Submission payload containing answers for a quiz."""

    answers: list[QuizAnswerSubmission] = Field(..., min_length=1)


class QuizAnswerResultResponse(BaseModel):
    """Graded breakdown for a single question."""

    question_id: int
    question_text: str
    options: list[str]
    student_answer: int
    correct_answer: int
    is_correct: bool
    earned_points: float
    max_points: float
    explanation: str
    ai_feedback: Optional[str] = None


class QuizAttemptResponse(BaseModel):
    """Persisted quiz attempt result."""

    id: int
    quiz_id: int
    quiz_title: str = ""
    course_id: int = 0
    user_id: int
    user_name: str = ""
    score: float
    max_score: float
    percentage: float
    started_at: datetime
    completed_at: Optional[datetime] = None
    answers: list[QuizAnswerResultResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
