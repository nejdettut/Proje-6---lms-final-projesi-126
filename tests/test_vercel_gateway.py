"""Vercel AI Gateway provider: token kaynağı ve model yedeği (ağ çağrısı yok)."""

from __future__ import annotations

import httpx
import pytest

from ai.providers import vercel_gateway_provider as vgp
from ai.request_context import current_oidc_token


class _FakeClient:
    def __init__(self, responses, seen):
        self._responses = list(responses)
        self._seen = seen

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def post(self, url, headers=None, json=None):
        self._seen.append({"auth": headers.get("Authorization"), "model": json["model"]})
        status, body = self._responses.pop(0)
        return httpx.Response(status, json=body, request=httpx.Request("POST", url))


def _ok(text="Merhaba"):
    return 200, {"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 3, "completion_tokens": 2}}


def test_uses_oidc_header_and_falls_back_on_unavailable_model(monkeypatch):
    monkeypatch.delenv("AI_GATEWAY_API_KEY", raising=False)
    monkeypatch.delenv("VERCEL_OIDC_TOKEN", raising=False)
    monkeypatch.setenv("AI_GATEWAY_MODELS", "a/one,b/two")
    monkeypatch.setattr(vgp.time, "sleep", lambda s: None)
    seen: list = []
    monkeypatch.setattr(
        vgp.httpx, "Client", lambda timeout=None: _FakeClient([(403, {}), _ok("Selam")], seen)
    )
    token = current_oidc_token.set("oidc-test")
    try:
        prov = vgp.VercelGatewayProvider(timeout_seconds=5)
        assert prov.is_configured()
        res = prov.generate("soru", system_instruction="sys")
    finally:
        current_oidc_token.reset(token)
    assert res.text == "Selam"
    assert res.model_name == "b/two"
    assert seen[0]["auth"] == "Bearer oidc-test"
    assert [s["model"] for s in seen] == ["a/one", "b/two"]


def test_retries_once_on_429_then_next_model(monkeypatch):
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "k")
    monkeypatch.setenv("AI_GATEWAY_MODELS", "a/one,b/two")
    monkeypatch.setattr(vgp.time, "sleep", lambda s: None)
    seen: list = []
    monkeypatch.setattr(
        vgp.httpx, "Client", lambda timeout=None: _FakeClient([(429, {}), (429, {}), _ok()], seen)
    )
    res = vgp.VercelGatewayProvider(timeout_seconds=5).generate("x")
    assert [s["model"] for s in seen] == ["a/one", "a/one", "b/two"]
    assert res.provider == "vercel-ai-gateway"


def test_not_configured_without_any_token(monkeypatch):
    monkeypatch.delenv("AI_GATEWAY_API_KEY", raising=False)
    monkeypatch.delenv("VERCEL_OIDC_TOKEN", raising=False)
    prov = vgp.VercelGatewayProvider()
    assert not prov.is_configured()
    with pytest.raises(Exception):
        prov.generate("x")
