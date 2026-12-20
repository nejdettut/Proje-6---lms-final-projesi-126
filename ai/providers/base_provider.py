"""Base interface for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class AIProviderResponse:
    """Standardized output returned by any AI provider."""

    text: str
    provider: str
    model_name: str
    input_tokens: int = 0
    output_tokens: int = 0


class BaseAIProvider(ABC):
    """Common provider interface for Gemini, Groq, and test mocks."""

    provider_name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if the provider has valid credentials configured."""
        raise NotImplementedError

    @abstractmethod
    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        expect_json: bool = False,
    ) -> AIProviderResponse:
        """Generate a completion for the given prompt."""
        raise NotImplementedError
