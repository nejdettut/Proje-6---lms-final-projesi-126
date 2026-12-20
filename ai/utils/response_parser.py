"""Safe JSON extraction and Pydantic validation for LLM outputs."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from backend.core.exceptions import AIServiceError
from backend.schemas.ai import (
    AIAnswerAnalysisData,
    AIGeneratedQuizQuestion,
    AISummaryData,
)

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def extract_json_payload(raw_text: str) -> Any:
    """Extract and decode JSON from raw LLM text (with or without markdown fences)."""
    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise AIServiceError(
            "AI returned an empty response.",
            status_code=502,
            error_code="AI_INVALID_JSON",
        )

    match = _JSON_FENCE_RE.search(cleaned)
    candidate = match.group(1).strip() if match else cleaned

    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        # Fallback: locate first '{' or '[' to last matching '}' or ']'
        start_obj = candidate.find("{")
        end_obj = candidate.rfind("}")
        if start_obj != -1 and end_obj > start_obj:
            try:
                return json.loads(candidate[start_obj : end_obj + 1])
            except json.JSONDecodeError:
                pass
        start_arr = candidate.find("[")
        end_arr = candidate.rfind("]")
        if start_arr != -1 and end_arr > start_arr:
            try:
                return json.loads(candidate[start_arr : end_arr + 1])
            except json.JSONDecodeError:
                pass

    raise AIServiceError(
        "AI returned an invalid JSON format.",
        status_code=502,
        error_code="AI_INVALID_JSON",
    )


def parse_summary_response(raw_text: str) -> AISummaryData:
    """Validate structured lesson summary output."""
    data = extract_json_payload(raw_text)
    if not isinstance(data, dict):
        raise AIServiceError(
            "AI summary response must be a JSON object.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        )
    try:
        return AISummaryData.model_validate(data)
    except ValidationError as exc:
        raise AIServiceError(
            "AI summary response failed schema validation.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        ) from exc


def parse_quiz_response(raw_text: str) -> list[AIGeneratedQuizQuestion]:
    """Validate generated multiple-choice quiz questions."""
    data = extract_json_payload(raw_text)
    if isinstance(data, dict) and "questions" in data:
        items = data["questions"]
    elif isinstance(data, list):
        items = data
    else:
        raise AIServiceError(
            "AI quiz response must contain a 'questions' list.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        )

    if not isinstance(items, list) or not items:
        raise AIServiceError(
            "AI quiz response contained no valid questions.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        )

    validated: list[AIGeneratedQuizQuestion] = []
    try:
        for item in items:
            validated.append(AIGeneratedQuizQuestion.model_validate(item))
    except ValidationError as exc:
        raise AIServiceError(
            "One or more AI-generated quiz questions failed validation.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        ) from exc

    return validated


def parse_answer_analysis_response(raw_text: str) -> AIAnswerAnalysisData:
    """Validate open-ended answer analysis output."""
    data = extract_json_payload(raw_text)
    if not isinstance(data, dict):
        raise AIServiceError(
            "AI answer analysis response must be a JSON object.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        )
    try:
        return AIAnswerAnalysisData.model_validate(data)
    except ValidationError as exc:
        raise AIServiceError(
            "AI answer analysis response failed schema validation.",
            status_code=502,
            error_code="AI_INVALID_SCHEMA",
        ) from exc
