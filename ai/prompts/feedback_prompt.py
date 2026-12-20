"""Prompt template for AI open-ended student answer analysis."""

from __future__ import annotations

FEEDBACK_SYSTEM_INSTRUCTION = (
    "You are a supportive academic evaluator providing advisory feedback on student answers. "
    "Return strictly valid JSON with keys: score (integer 0 to 100), "
    "strengths (list of strings), improvements (list of strings), feedback (string). "
    "Be fair, clear, and explainable."
)


def build_feedback_prompt(
    *,
    question: str,
    reference_answer: str,
    student_answer: str,
    criteria: str = "",
    language: str = "tr",
) -> str:
    """Build structured prompt for analyzing an open-ended student answer."""
    criteria_block = f"Evaluation Criteria: {criteria}\n" if criteria else ""
    return (
        f"Language: {language}\n"
        f"Question: {question}\n"
        f"Reference Answer: {reference_answer}\n"
        f"{criteria_block}"
        f"Student Answer: {student_answer}\n\n"
        "Return strictly valid JSON matching:\n"
        '{"score": 80, "strengths": ["..."], "improvements": ["..."], "feedback": "..."}'
    )
