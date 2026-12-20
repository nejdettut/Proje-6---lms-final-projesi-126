"""Groq AI provider using the official groq Python SDK."""

from __future__ import annotations

from ai.providers.base_provider import AIProviderResponse, BaseAIProvider
from backend.core.exceptions import AIServiceError


class GroqProvider(BaseAIProvider):
    """Groq provider implementation."""

    provider_name = "groq"

    def __init__(
        self,
        api_key: str,
        model_name: str,
        timeout_seconds: int = 30,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model_name = (model_name or "").strip()
        self.timeout_seconds = timeout_seconds

    def is_configured(self) -> bool:
        return bool(self.api_key) and self.api_key != "your_groq_api_key"

    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        expect_json: bool = False,
    ) -> AIProviderResponse:
        if not self.is_configured():
            raise AIServiceError(
                "Groq API key is not configured.",
                status_code=503,
                error_code="AI_KEY_MISSING",
            )
        if not self.model_name:
            raise AIServiceError(
                "Groq model name is not configured.",
                status_code=500,
                error_code="AI_MODEL_MISSING",
            )

        try:
            from groq import Groq
        except ImportError as exc:
            raise AIServiceError(
                "groq SDK is not installed.",
                status_code=500,
                error_code="AI_SDK_MISSING",
            ) from exc

        try:
            client = Groq(api_key=self.api_key, timeout=float(self.timeout_seconds))
            messages: list[dict[str, str]] = []
            if system_instruction:
                messages.append({"role": "system", "content": system_instruction})
            messages.append({"role": "user", "content": prompt})

            kwargs: dict = {
                "model": self.model_name,
                "messages": messages,
                "temperature": 0.3 if expect_json else 0.6,
            }
            if expect_json:
                kwargs["response_format"] = {"type": "json_object"}

            completion = client.chat.completions.create(**kwargs)
            choice = completion.choices[0] if completion.choices else None
            text = (choice.message.content or "").strip() if choice and choice.message else ""
            if not text:
                raise AIServiceError(
                    "Groq returned an empty response.",
                    status_code=502,
                    error_code="AI_EMPTY_RESPONSE",
                )

            usage = getattr(completion, "usage", None)
            in_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
            out_tokens = int(getattr(usage, "completion_tokens", 0) or 0)

            return AIProviderResponse(
                text=text,
                provider=self.provider_name,
                model_name=self.model_name,
                input_tokens=in_tokens,
                output_tokens=out_tokens,
            )
        except AIServiceError:
            raise
        except TimeoutError as exc:
            raise AIServiceError(
                "Groq request timed out. Please try again.",
                status_code=504,
                error_code="AI_TIMEOUT",
            ) from exc
        except Exception as exc:
            msg = str(exc).lower()
            if "api key" in msg or "401" in msg or "unauthorized" in msg:
                raise AIServiceError(
                    "Groq API key is invalid or unauthorized.",
                    status_code=502,
                    error_code="AI_AUTH_ERROR",
                ) from exc
            if "rate" in msg or "429" in msg or "quota" in msg:
                raise AIServiceError(
                    "Groq quota or rate limit exceeded.",
                    status_code=429,
                    error_code="AI_QUOTA_EXCEEDED",
                ) from exc
            if "timeout" in msg or "timed out" in msg:
                raise AIServiceError(
                    "Groq request timed out.",
                    status_code=504,
                    error_code="AI_TIMEOUT",
                ) from exc
            raise AIServiceError(
                "Groq provider encountered an error while generating a response.",
                status_code=502,
                error_code="AI_PROVIDER_ERROR",
            ) from exc
