"""Pydantic schemas for AI endpoints and structured LLM outputs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

SummaryLength = Literal["short", "medium", "detailed"]
DifficultyLevel = Literal["easy", "medium", "hard"]
StudentLevel = Literal["beginner", "intermediate", "advanced"]
ProviderChoice = Literal["gemini", "groq"]


class SummarizeRequest(BaseModel):
    """Request to summarize a lesson (by lesson_id or direct content)."""

    lesson_id: Optional[int] = Field(default=None, ge=1)
    lesson_title: Optional[str] = Field(default=None, max_length=200)
    lesson_content: Optional[str] = Field(default=None, max_length=50000)
    length: SummaryLength = "medium"
    level: StudentLevel = "beginner"
    language: str = Field(default="tr", min_length=2, max_length=10)
    provider: Optional[ProviderChoice] = None

    @model_validator(mode="after")
    def _ensure_source(self) -> SummarizeRequest:
        if self.lesson_id is None and not (self.lesson_content and self.lesson_content.strip()):
            raise ValueError("Either lesson_id or non-empty lesson_content must be provided.")
        return self


class AISummaryData(BaseModel):
    """Structured lesson summary output."""

    short_summary: str = Field(..., min_length=1)
    key_concepts: list[str] = Field(default_factory=list)
    important_points: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)


class SummarizeResponse(BaseModel):
    """API response for lesson summarization."""

    summary: AISummaryData
    provider: str
    model_name: str
    disclaimer: str = "Bu özet yapay zeka tarafından oluşturulmuştur ve orijinal dersin yerine geçmez."


class GenerateQuizRequest(BaseModel):
    """Request to generate multiple-choice questions from a lesson."""

    lesson_id: Optional[int] = Field(default=None, ge=1)
    lesson_content: Optional[str] = Field(default=None, max_length=50000)
    num_questions: int = Field(default=5, ge=1, le=15)
    difficulty: DifficultyLevel = "medium"
    language: str = Field(default="tr", min_length=2, max_length=10)
    provider: Optional[ProviderChoice] = None

    @model_validator(mode="after")
    def _ensure_source(self) -> GenerateQuizRequest:
        if self.lesson_id is None and not (self.lesson_content and self.lesson_content.strip()):
            raise ValueError("Either lesson_id or non-empty lesson_content must be provided.")
        return self


class AIGeneratedQuizQuestion(BaseModel):
    """Validated multiple-choice question produced by AI."""

    question: str = Field(..., min_length=3)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_answer: int = Field(..., ge=0)
    explanation: str = Field(default="")
    difficulty: DifficultyLevel = "medium"

    @model_validator(mode="after")
    def _validate_question(self) -> AIGeneratedQuizQuestion:
        if not self.question.strip():
            raise ValueError("Question text cannot be empty.")
        if any(not opt.strip() for opt in self.options):
            raise ValueError("Quiz options cannot be empty.")
        if self.correct_answer >= len(self.options):
            raise ValueError("correct_answer index must reference a valid option.")
        return self


class GenerateQuizResponse(BaseModel):
    """API response for AI quiz generation (for instructor review before saving)."""

    questions: list[AIGeneratedQuizQuestion]
    provider: str
    model_name: str
    note: str = "Yapay zeka tarafından üretilen sorular kaydedilmeden önce eğitmen tarafından gözden geçirilmelidir."


class AnalyzeAnswerRequest(BaseModel):
    """Request to analyze an open-ended student answer."""

    question: str = Field(..., min_length=3, max_length=2000)
    reference_answer: str = Field(..., min_length=1, max_length=5000)
    student_answer: str = Field(..., min_length=1, max_length=5000)
    criteria: str = Field(default="", max_length=2000)
    language: str = Field(default="tr", min_length=2, max_length=10)
    provider: Optional[ProviderChoice] = None


class AIAnswerAnalysisData(BaseModel):
    """Validated open-ended answer evaluation."""

    score: int = Field(..., ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    feedback: str = Field(..., min_length=1)


class AnalyzeAnswerResponse(BaseModel):
    """API response for AI answer analysis."""

    analysis: AIAnswerAnalysisData
    provider: str
    model_name: str
    disclaimer: str = "Bu değerlendirme yapay zeka önerisidir; kritik notlandırma kararları için eğitmen onayı gerekir."


class TutorRequest(BaseModel):
    """Request to ask the AI learning assistant a question."""

    question: str = Field(..., min_length=2, max_length=3000)
    lesson_id: Optional[int] = Field(default=None, ge=1)
    level: StudentLevel = "beginner"
    language: str = Field(default="tr", min_length=2, max_length=10)
    provider: Optional[ProviderChoice] = None


class TutorResponse(BaseModel):
    """API response from the AI learning assistant."""

    answer: str
    lesson_id: Optional[int] = None
    lesson_title: Optional[str] = None
    provider: str
    model_name: str
    disclaimer: str = "Yapay zeka yanıtları öğrenme desteği içindir; ders kaynaklarıyla birlikte değerlendirilmelidir."


class AIUsageLogResponse(BaseModel):
    """Metadata row for AI usage tracking."""

    id: int
    user_id: int
    feature: str
    provider: str
    model_name: str
    input_tokens: int
    output_tokens: int
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
