"""Prompt template for AI lesson summarization."""

from __future__ import annotations

SUMMARY_SYSTEM_INSTRUCTION = (
    "You are an expert educational content summarizer for an LMS platform. "
    "Return valid JSON only with keys: short_summary (string), key_concepts (list of strings), "
    "important_points (list of strings), learning_outcomes (list of strings). "
    "Stay faithful to the provided lesson content and do not invent unrelated facts."
)


def build_summary_prompt(
    *,
    lesson_title: str,
    lesson_content: str,
    length: str = "medium",
    level: str = "beginner",
    language: str = "tr",
) -> str:
    """Build structured prompt for lesson summarization."""
    return (
        f"Language: {language}\n"
        f"Student Level: {level}\n"
        f"Desired Summary Length: {length}\n"
        f"Lesson Title: {lesson_title}\n\n"
        f"Lesson Content:\n{lesson_content}\n\n"
        "Respond strictly in JSON matching:\n"
        '{"short_summary": "...", "key_concepts": ["..."], '
        '"important_points": ["..."], "learning_outcomes": ["..."]}'
    )
