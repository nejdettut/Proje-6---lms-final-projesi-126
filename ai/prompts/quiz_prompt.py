"""Prompt template for AI multiple-choice quiz generation."""

from __future__ import annotations

QUIZ_SYSTEM_INSTRUCTION = (
    "You are an instructional designer creating multiple-choice quiz questions for an LMS. "
    "Return strictly valid JSON with a top-level object containing a 'questions' list. "
    "Each question must have: question (non-empty string), options (list of exactly 4 strings), "
    "correct_answer (integer index 0..3), explanation (string), difficulty (easy|medium|hard)."
)


def build_quiz_prompt(
    *,
    lesson_content: str,
    num_questions: int = 5,
    difficulty: str = "medium",
    language: str = "tr",
) -> str:
    """Build structured prompt for generating multiple-choice questions."""
    return (
        f"Language: {language}\n"
        f"Number of Questions: {num_questions}\n"
        f"Difficulty: {difficulty}\n\n"
        f"Source Lesson Content:\n{lesson_content}\n\n"
        "Return strictly valid JSON in this exact structure:\n"
        '{"questions": [{"question": "...", "options": ["A", "B", "C", "D"], '
        '"correct_answer": 0, "explanation": "...", "difficulty": "medium"}]}'
    )
