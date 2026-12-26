"""Vercel AI Gateway provider (OpenAI-compatible chat completions).

Vercel'de konuşlu fonksiyonlarda API anahtarı gerekmez: Vercel her çağrıya
projenin OIDC token'ını ``x-vercel-oidc-token`` başlığıyla gönderir. Bu başlık
``ai.request_context`` içindeki ContextVar'a middleware tarafından yazılır.
Token sırası: AI_GATEWAY_API_KEY env -> istek başlığı -> VERCEL_OIDC_TOKEN env.

Ücretsiz katmanda yalnızca bazı modeller ve düşük hız sınırları vardır; bu
yüzden birden fazla aday model sırayla denenir (AI_GATEWAY_MODELS ile
virgülle ayrılmış liste verilebilir).
"""

from __future__ import annotations

import logging
import os
import time

import httpx

from ai.providers.base_provider import AIProviderResponse, BaseAIProvider
from ai.request_context import current_oidc_token
from backend.core.exceptions import AIServiceError

logger = logging.getLogger(__name__)

GATEWAY_URL = "https://ai-gateway.vercel.sh/v1/chat/completions"
DEFAULT_MODELS = (
    "google/gemini-2.5-flash-lite",
    "openai/gpt-5-nano",
    "google/gemini-3.1-flash-lite",
)
# Bir sonraki modele geçmeyi gerektiren durumlar (model yok / ücretsiz katman dışı /
# hız sınırı / sağlayıcı hatası).
_NEXT_MODEL_STATUSES = {400, 402, 403, 404, 422, 429, 500, 502, 503, 504}


def _candidate_models() -> list[str]:
    raw = os.getenv("AI_GATEWAY_MODELS", "").strip()
    models = [m.strip() for m in raw.split(",") if m.strip()] if raw else list(DEFAULT_MODELS)
    return models


def _gateway_message(resp: httpx.Response) -> str:
    """Short, token-free error message from the gateway response body."""
    try:
        data = resp.json()
        err = data.get("error") if isinstance(data, dict) else None
        msg = (err.get("message") if isinstance(err, dict) else err) or data.get("message") or ""
    except Exception:
        msg = resp.text or ""
    return str(msg)[:240]


def _token() -> str:
    return (
        os.getenv("AI_GATEWAY_API_KEY", "").strip()
        or (current_oidc_token.get() or "").strip()
        or os.getenv("VERCEL_OIDC_TOKEN", "").strip()
    )


class VercelGatewayProvider(BaseAIProvider):
    """Calls Vercel AI Gateway with OIDC (no stored key) or AI_GATEWAY_API_KEY."""

    provider_name = "vercel-ai-gateway"

    def __init__(self, timeout_seconds: int = 30) -> None:
        self.timeout_seconds = timeout_seconds
        self.model_name = _candidate_models()[0]

    def is_configured(self) -> bool:
        return bool(_token())

    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        expect_json: bool = False,
    ) -> AIProviderResponse:
        token = _token()
        if not token:
            raise AIServiceError(
                "Vercel AI Gateway kimlik bilgisi bulunamadı.",
                status_code=503,
                error_code="AI_KEY_MISSING",
            )

        messages: list[dict[str, str]] = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        last_error: AIServiceError | None = None
        deadline = time.monotonic() + max(10, self.timeout_seconds * 2)
        with httpx.Client(timeout=float(self.timeout_seconds)) as client:
            for model in _candidate_models():
                for attempt in range(2):  # 429'da bir kez kısa bekleyip tekrar dene
                    if time.monotonic() > deadline:
                        break
                    body: dict = {
                        "model": model,
                        "messages": messages,
                        "temperature": 0.3 if expect_json else 0.6,
                    }
                    if expect_json:
                        body["response_format"] = {"type": "json_object"}
                    try:
                        resp = client.post(
                            GATEWAY_URL,
                            headers={"Authorization": f"Bearer {token}"},
                            json=body,
                        )
                    except httpx.TimeoutException:
                        last_error = AIServiceError(
                            "Yapay zekâ isteği zaman aşımına uğradı.",
                            status_code=504,
                            error_code="AI_TIMEOUT",
                        )
                        break
                    except httpx.HTTPError:
                        last_error = AIServiceError(
                            "Yapay zekâ servisine ulaşılamadı.",
                            status_code=502,
                            error_code="AI_PROVIDER_ERROR",
                        )
                        break

                    if resp.status_code == 200:
                        data = resp.json()
                        choices = data.get("choices") or []
                        text = ""
                        if choices:
                            text = ((choices[0].get("message") or {}).get("content") or "").strip()
                        if not text:
                            last_error = AIServiceError(
                                "Yapay zekâ boş yanıt döndürdü.",
                                status_code=502,
                                error_code="AI_EMPTY_RESPONSE",
                            )
                            break
                        usage = data.get("usage") or {}
                        return AIProviderResponse(
                            text=text,
                            provider=self.provider_name,
                            model_name=model,
                            input_tokens=int(usage.get("prompt_tokens") or 0),
                            output_tokens=int(usage.get("completion_tokens") or 0),
                        )

                    if resp.status_code in (401,):
                        raise AIServiceError(
                            "Vercel AI Gateway kimlik doğrulaması başarısız.",
                            status_code=502,
                            error_code="AI_AUTH_ERROR",
                        )
                    if resp.status_code == 429:
                        last_error = AIServiceError(
                            "Yapay zekâ şu an yoğun, lütfen biraz sonra tekrar deneyin.",
                            status_code=429,
                            error_code="AI_QUOTA_EXCEEDED",
                        )
                        if attempt == 0:
                            time.sleep(2)
                            continue
                        break
                    if resp.status_code in _NEXT_MODEL_STATUSES:
                        logger.warning("AI Gateway %s (%s): %s", resp.status_code, model, _gateway_message(resp))
                        last_error = AIServiceError(
                            "Yapay zekâ servisi şu an kullanılamıyor. Lütfen biraz sonra tekrar deneyin.",
                            status_code=502,
                            error_code="AI_PROVIDER_ERROR",
                        )
                        break
                    last_error = AIServiceError(
                        f"Yapay zekâ servisi hata verdi ({resp.status_code}).",
                        status_code=502,
                        error_code="AI_PROVIDER_ERROR",
                    )
                    break

        raise last_error or AIServiceError(
            "Yapay zekâ servisi yanıt vermedi.",
            status_code=502,
            error_code="AI_PROVIDER_ERROR",
        )
