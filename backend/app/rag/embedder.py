"""Embedding generation using litellm."""

from typing import cast

import litellm

from app.config import settings


async def embed_text(text: str, model: str = "text-embedding-3-small") -> list[float]:
    """Generate an embedding for the given text."""
    try:
        # Handle different providers
        if model.startswith("openai/"):
            api_key = settings.openai_api_key
        else:
            api_key = settings.openai_api_key  # Default to OpenAI embeddings

        response = await litellm.aembedding(
            model=model,
            input=[text],
            api_key=api_key,
        )
        return cast(list[float], response.data[0]["embedding"])
    except Exception as e:
        raise ValueError(f"Embedding failed: {e}")


async def embed_texts(texts: list[str], model: str = "text-embedding-3-small") -> list[list[float]]:
    """Generate embeddings for multiple texts."""
    try:
        api_key = settings.openai_api_key
        response = await litellm.aembedding(
            model=model,
            input=texts,
            api_key=api_key,
        )
        return cast(list[list[float]], [item["embedding"] for item in response.data])
    except Exception as e:
        raise ValueError(f"Batch embedding failed: {e}")
