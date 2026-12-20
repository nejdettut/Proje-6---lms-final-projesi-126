"""Google Gemini AI provider using the official google-genai SDK."""

from __future__ import annotations

from ai.providers.base_provider import AIProviderResponse, BaseAIProvider
from backend.core.exceptions import AIServiceError


class GeminiProvider(BaseAIProvider):
    """Gemini provider implementation via google-genai."""

    provider_name = "gemini"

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
        return bool(self.api_key) and self.api_key != "your_gemini_api_key"

    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        expect_json: bool = False,
    ) -> AIProviderResponse:
        if not self.is_configured():
            raise AIServiceError(
                "Gemini API key is not configured.",
                status_code=503,
                error_code="AI_KEY_MISSING",
            )
        if not self.model_name:
            raise AIServiceError(
                "Gemini model name is not configured.",
                status_code=500,
                error_code="AI_MODEL_MISSING",
            )

        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise AIServiceError(
                "google-genai SDK is not installed.",
                status_code=500,
                error_code="AI_SDK_MISSING",
            ) from exc

        try:
            client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
            )
            config_kwargs: dict = {}
            if system_instruction:
                config_kwargs["system_instruction"] = system_instruction
            if expect_json:
                config_kwargs["response_mime_type"] = "application/json"

            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(**config_kwargs) if config_kwargs else None,
            )
            text = (response.text or "").strip()
            if not text:
                raise AIServiceError(
                    "Gemini returned an empty response.",
                    status_code=502,
                    error_code="AI_EMPTY_RESPONSE",
                )

            usage = getattr(response, "usage_metadata", None)
            in_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
            out_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)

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
                "Gemini request timed out. Please try again.",
                status_code=504,
                error_code="AI_TIMEOUT",
            ) from exc
        except Exception as exc:
            msg = str(exc).lower()
            if "api key" in msg or "unauthenticated" in msg or "401" in msg:
                raise AIServiceError(
                    "Gemini API key is invalid or unauthorized.",
                    status_code=502,
                    error_code="AI_AUTH_ERROR",
                ) from exc
            if "quota" in msg or "429" in msg or "rate" in msg:
                raise AIServiceError(
                    "Gemini quota or rate limit exceeded.",
                    status_code=429,
                    error_code="AI_QUOTA_EXCEEDED",
                ) from exc
            if "timeout" in msg or "timed out" in msg:
                raise AIServiceError(
                    "Gemini request timed out.",
                    status_code=504,
                    error_code="AI_TIMEOUT",
                ) from exc
            raise AIServiceError(
                "Gemini provider encountered an error while generating a response.",
                status_code=502,
                error_code="AI_PROVIDER_ERROR",
            ) from exc
