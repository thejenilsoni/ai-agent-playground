"""Provider routes - list available LLM providers and models."""

from typing import Any

import httpx
from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/api/providers", tags=["providers"])


class ProviderInfo(BaseModel):
    """Information about an LLM provider."""

    name: str
    display_name: str
    models: list[str]
    available: bool
    requires_api_key: bool


class ValidateKeyRequest(BaseModel):
    """Request to validate an API key."""

    provider: str
    api_key: str


class ValidateKeyResponse(BaseModel):
    """Response for key validation."""

    valid: bool
    message: str


@router.get("", response_model=list[ProviderInfo])
async def list_providers() -> list[ProviderInfo]:
    """List available LLM providers and their models."""
    providers = []

    # OpenAI
    providers.append(
        ProviderInfo(
            name="openai",
            display_name="OpenAI",
            models=[
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo",
                "gpt-3.5-turbo",
                "o1-preview",
                "o1-mini",
            ],
            available=bool(settings.openai_api_key),
            requires_api_key=True,
        )
    )

    # Anthropic
    providers.append(
        ProviderInfo(
            name="anthropic",
            display_name="Anthropic",
            models=[
                "claude-sonnet-4-20250514",
                "claude-3-5-haiku-20241022",
                "claude-3-opus-20240229",
            ],
            available=bool(settings.anthropic_api_key),
            requires_api_key=True,
        )
    )

    # Google Gemini
    providers.append(
        ProviderInfo(
            name="gemini",
            display_name="Google Gemini",
            models=[
                "gemini-2.0-flash",
                "gemini-1.5-pro",
                "gemini-1.5-flash",
            ],
            available=bool(settings.gemini_api_key),
            requires_api_key=True,
        )
    )

    # Ollama (local)
    ollama_available = await _check_ollama()
    ollama_models = await _get_ollama_models() if ollama_available else []
    providers.append(
        ProviderInfo(
            name="ollama",
            display_name="Ollama (Local)",
            models=ollama_models,
            available=ollama_available,
            requires_api_key=False,
        )
    )

    return providers


@router.post("/validate", response_model=ValidateKeyResponse)
async def validate_api_key(request: ValidateKeyRequest) -> ValidateKeyResponse:
    """Validate an API key against a provider."""
    # Basic validation - just check that the key is not empty and has expected prefix
    if not request.api_key or len(request.api_key) < 10:
        return ValidateKeyResponse(valid=False, message="API key is too short")

    key_prefixes = {
        "openai": "sk-",
        "anthropic": "sk-ant-",
        "gemini": "AI",
    }

    expected_prefix = key_prefixes.get(request.provider)
    if expected_prefix and not request.api_key.startswith(expected_prefix):
        return ValidateKeyResponse(
            valid=False,
            message=f"API key doesn't match expected format for {request.provider}",
        )

    return ValidateKeyResponse(valid=True, message="API key format looks valid")


async def _check_ollama() -> bool:
    """Check if Ollama is running."""
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            return response.status_code == 200
    except Exception:
        return False


async def _get_ollama_models() -> list[str]:
    """Get list of available Ollama models."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
    except Exception:
        pass
    return []
