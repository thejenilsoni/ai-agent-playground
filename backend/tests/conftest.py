"""Shared pytest fixtures for backend tests.

None of these tests hit a real network or require API keys: the embedder's
underlying `litellm.aembedding` call and the LLM completion layer are always
monkeypatched with deterministic fakes.
"""

import hashlib

import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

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


# ---------------------------------------------------------------------------
# API-level fixtures: a fresh temp-file SQLite DB per test, wired into the
# FastAPI app via the `get_db` dependency override, plus an async HTTP client
# talking to the app in-process (ASGITransport - no real network, and the
# app's lifespan is never triggered so the real `backend/data/playground.db`
# is never touched).
# ---------------------------------------------------------------------------


@pytest.fixture
async def db_engine(tmp_path):
    """A fresh SQLite (aiosqlite) engine backed by a temp file, tables created."""
    # Import all model modules so their tables are registered on Base.metadata
    # before create_all runs (models only register themselves as a side
    # effect of being imported).
    import app.models.agent  # noqa: F401
    import app.models.knowledge_base  # noqa: F401
    import app.models.run  # noqa: F401
    import app.models.template  # noqa: F401
    from app.database import Base

    db_path = tmp_path / "test.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest.fixture
async def client(db_engine, tmp_path, monkeypatch):
    """An httpx.AsyncClient wired to the FastAPI app with an isolated test DB.

    Overrides the `get_db` dependency so every route uses `db_engine` instead
    of the real database, and points `settings.upload_dir` at a temp
    directory so knowledge-base document uploads don't write into the repo.
    """
    from app.config import settings
    from app.database import get_db
    from app.main import app

    session_factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def _get_test_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _get_test_db
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.pop(get_db, None)
