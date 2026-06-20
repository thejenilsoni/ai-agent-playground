"""Model registry - listing and validating available models."""

from dataclasses import dataclass


@dataclass
class ModelInfo:
    """Information about an available model."""

    id: str
    display_name: str
    provider: str
    max_tokens: int
    supports_tools: bool
    supports_streaming: bool


# Registry of known models and their capabilities
MODEL_REGISTRY: dict[str, ModelInfo] = {
    # OpenAI
    "openai/gpt-4o": ModelInfo(
        id="openai/gpt-4o",
        display_name="GPT-4o",
        provider="openai",
        max_tokens=128000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "openai/gpt-4o-mini": ModelInfo(
        id="openai/gpt-4o-mini",
        display_name="GPT-4o Mini",
        provider="openai",
        max_tokens=128000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "openai/gpt-4-turbo": ModelInfo(
        id="openai/gpt-4-turbo",
        display_name="GPT-4 Turbo",
        provider="openai",
        max_tokens=128000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "openai/gpt-3.5-turbo": ModelInfo(
        id="openai/gpt-3.5-turbo",
        display_name="GPT-3.5 Turbo",
        provider="openai",
        max_tokens=16385,
        supports_tools=True,
        supports_streaming=True,
    ),
    # Anthropic
    "anthropic/claude-sonnet-4-20250514": ModelInfo(
        id="anthropic/claude-sonnet-4-20250514",
        display_name="Claude 3.5 Sonnet",
        provider="anthropic",
        max_tokens=200000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "anthropic/claude-3-5-haiku-20241022": ModelInfo(
        id="anthropic/claude-3-5-haiku-20241022",
        display_name="Claude 3.5 Haiku",
        provider="anthropic",
        max_tokens=200000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "anthropic/claude-3-opus-20240229": ModelInfo(
        id="anthropic/claude-3-opus-20240229",
        display_name="Claude 3 Opus",
        provider="anthropic",
        max_tokens=200000,
        supports_tools=True,
        supports_streaming=True,
    ),
    # Google Gemini
    "gemini/gemini-2.0-flash": ModelInfo(
        id="gemini/gemini-2.0-flash",
        display_name="Gemini 2.0 Flash",
        provider="gemini",
        max_tokens=1000000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "gemini/gemini-1.5-pro": ModelInfo(
        id="gemini/gemini-1.5-pro",
        display_name="Gemini 1.5 Pro",
        provider="gemini",
        max_tokens=2000000,
        supports_tools=True,
        supports_streaming=True,
    ),
    "gemini/gemini-1.5-flash": ModelInfo(
        id="gemini/gemini-1.5-flash",
        display_name="Gemini 1.5 Flash",
        provider="gemini",
        max_tokens=1000000,
        supports_tools=True,
        supports_streaming=True,
    ),
}


def get_model_info(model_id: str) -> ModelInfo | None:
    """Get information about a specific model."""
    return MODEL_REGISTRY.get(model_id)


def list_models(provider: str | None = None) -> list[ModelInfo]:
    """List all available models, optionally filtered by provider."""
    models = list(MODEL_REGISTRY.values())
    if provider:
        models = [m for m in models if m.provider == provider]
    return models


def validate_model_id(model_id: str) -> bool:
    """Check if a model ID is valid and known."""
    # Known models
    if model_id in MODEL_REGISTRY:
        return True
    # Ollama models are dynamic, so we accept any ollama/ model
    if model_id.startswith("ollama/"):
        return True
    return False


def get_provider_from_model(model_id: str) -> str:
    """Extract the provider name from a model ID."""
    if "/" in model_id:
        return model_id.split("/")[0]
    return "openai"  # Default
