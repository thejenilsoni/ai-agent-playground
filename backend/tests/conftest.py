"""Shared pytest fixtures for backend tests.

None of these tests hit a real network or require API keys: the embedder's
underlying `litellm.aembedding` call and the LLM completion layer are always
monkeypatched with deterministic fakes.
"""

import hashlib

import numpy as np
import pytest

EMBED_DIM = 64


def hash_embed(text: str) -> list[float]:
    """Deterministic bag-of-words-hash embedding.

    Stands in for a real embedding model in tests: words are hashed into a
    fixed-size vector so that texts sharing vocabulary end up with higher
    cosine similarity than unrelated texts, without any network call.
    """
    vec = np.zeros(EMBED_DIM, dtype=np.float32)
    for word in text.lower().split():
        digest = int(hashlib.md5(word.encode()).hexdigest(), 16)
        idx = digest % EMBED_DIM
        sign = 1.0 if (digest // EMBED_DIM) % 2 == 0 else -1.0
        vec[idx] += sign
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.tolist()


class FakeEmbeddingResponse:
    """Mimics the shape of litellm's embedding response (`.data[i]["embedding"]`)."""

    def __init__(self, texts: list[str]):
        self.data = [{"embedding": hash_embed(t)} for t in texts]


@pytest.fixture
def fake_aembedding(monkeypatch):
    """Monkeypatch litellm.aembedding with a deterministic local embedding.

    embedder.py hard-requires a real OpenAI-compatible API key when talking to
    litellm for real; this fixture replaces that network call so embedder.py's
    own code path (batching, response parsing) is still exercised.
    """
    import litellm

    async def _fake(model, input, api_key=None, **kwargs):
        return FakeEmbeddingResponse(input)

    monkeypatch.setattr(litellm, "aembedding", _fake)
    return _fake
