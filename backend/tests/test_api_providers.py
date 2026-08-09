"""API-level tests for /api/providers (backend/app/api/routes/providers.py).

`list_providers` probes a local Ollama server via httpx; that's monkeypatched
here (`_check_ollama`/`_get_ollama_models`) so tests never make a real network
call regardless of whether Ollama happens to be running in the test
environment. `validate_api_key` is pure local string/format logic - it never
calls out to a real provider - so it needs no mocking.
"""

import pytest

import app.api.routes.providers as providers_module


@pytest.fixture(autouse=True)
def no_real_ollama_probe(monkeypatch):
    async def _fake_check_ollama():
        return False

    async def _fake_get_ollama_models():
        return []

    monkeypatch.setattr(providers_module, "_check_ollama", _fake_check_ollama)
    monkeypatch.setattr(providers_module, "_get_ollama_models", _fake_get_ollama_models)


async def test_list_providers(client):
    resp = await client.get("/api/providers")
    assert resp.status_code == 200
    providers = resp.json()
    names = {p["name"] for p in providers}
    assert names == {"openai", "anthropic", "gemini", "ollama"}

    ollama = next(p for p in providers if p["name"] == "ollama")
    assert ollama["available"] is False
    assert ollama["models"] == []
    assert ollama["requires_api_key"] is False

    openai = next(p for p in providers if p["name"] == "openai")
    assert openai["requires_api_key"] is True
    assert "gpt-4o" in openai["models"]


async def test_list_providers_ollama_available_when_reachable(client, monkeypatch):
    async def _fake_check_ollama():
        return True

    async def _fake_get_ollama_models():
        return ["llama3.1", "mistral"]

    monkeypatch.setattr(providers_module, "_check_ollama", _fake_check_ollama)
    monkeypatch.setattr(providers_module, "_get_ollama_models", _fake_get_ollama_models)

    resp = await client.get("/api/providers")
    ollama = next(p for p in resp.json() if p["name"] == "ollama")
    assert ollama["available"] is True
    assert ollama["models"] == ["llama3.1", "mistral"]


async def test_validate_key_valid_openai_key(client):
    resp = await client.post(
        "/api/providers/validate",
        json={"provider": "openai", "api_key": "sk-abcdefghijklmnop"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["valid"] is True


async def test_validate_key_too_short_is_invalid(client):
    resp = await client.post(
        "/api/providers/validate",
        json={"provider": "openai", "api_key": "sk-123"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["valid"] is False
    assert "too short" in body["message"]


async def test_validate_key_wrong_prefix_is_invalid(client):
    resp = await client.post(
        "/api/providers/validate",
        json={"provider": "anthropic", "api_key": "sk-not-the-right-prefix"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["valid"] is False
    assert "doesn't match expected format" in body["message"]


async def test_validate_key_unknown_provider_only_checks_length(client):
    resp = await client.post(
        "/api/providers/validate",
        json={"provider": "some_future_provider", "api_key": "a-long-enough-key"},
    )
    assert resp.status_code == 200
    assert resp.json()["valid"] is True


async def test_validate_key_empty_key_is_invalid(client):
    resp = await client.post(
        "/api/providers/validate",
        json={"provider": "openai", "api_key": ""},
    )
    assert resp.status_code == 200
    assert resp.json()["valid"] is False


async def test_validate_key_missing_fields_returns_422(client):
    resp = await client.post("/api/providers/validate", json={"provider": "openai"})
    assert resp.status_code == 422
