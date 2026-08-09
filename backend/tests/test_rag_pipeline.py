"""Exercises the RAG pipeline end-to-end: loader -> splitter -> embedder -> vectorstore.

NOTE on embedder.py: `app/rag/embedder.py` has no local/deterministic fallback.
`embed_text`/`embed_texts` always call `litellm.aembedding(...)`, which for the
default "text-embedding-3-small" model requires a real OpenAI API key (or a
key for whatever litellm-compatible provider the caller names). There is no
offline mode. These tests exercise embedder.py's own code (batching, response
parsing, error handling) while monkeypatching the network boundary
(`litellm.aembedding`) with a deterministic fake so nothing here needs a real
API key or network access - see `fake_aembedding` in conftest.py.
"""

import pytest

from app.engine.context import ExecutionContext
from app.engine.node_handlers.rag_retriever import handle_rag_retriever
from app.rag.embedder import embed_text, embed_texts
from app.rag.loader import load_document
from app.rag.splitter import split_text
from app.rag.vectorstore import (
    VectorStore,
    get_vectorstore,
    register_vectorstore,
    unregister_vectorstore,
)

SAMPLE_DOC = """# Company Handbook

## Vacation Policy
Employees are entitled to 20 days of paid vacation per year. Vacation \
requests must be submitted at least two weeks in advance through the HR \
portal.

## Remote Work Policy
Employees may work remotely up to three days per week. Remote work requires \
manager approval and a stable internet connection.

## Expense Reimbursement
All business expenses must be submitted within 30 days of the purchase \
date. Receipts are required for any expense over $25.

## Code of Conduct
Employees are expected to treat colleagues with respect and \
professionalism at all times. Harassment of any kind will not be tolerated.
"""


@pytest.fixture
def doc_path(tmp_path):
    p = tmp_path / "handbook.md"
    p.write_text(SAMPLE_DOC, encoding="utf-8")
    return str(p)


# ---------------------------------------------------------------------------
# loader.py
# ---------------------------------------------------------------------------


async def test_load_markdown_document(doc_path):
    text = await load_document(doc_path, "md")
    assert "Vacation Policy" in text
    assert "Code of Conduct" in text


async def test_load_txt_document(tmp_path):
    p = tmp_path / "note.txt"
    p.write_text("hello world", encoding="utf-8")
    text = await load_document(str(p), "txt")
    assert text == "hello world"


async def test_load_unsupported_type_raises():
    with pytest.raises(ValueError, match="Unsupported file type"):
        await load_document("whatever.xyz", "docx")


# ---------------------------------------------------------------------------
# splitter.py
# ---------------------------------------------------------------------------


def test_split_text_character_strategy_produces_multiple_chunks():
    text = ("A" * 50 + " ") + ("B" * 50 + " ") + ("C" * 50)
    chunks = split_text(text, chunk_size=60, chunk_overlap=10, strategy="character")
    assert len(chunks) >= 2
    assert all(chunks)


def test_split_text_sentence_strategy_preserves_all_sentences():
    text = "Sentence one. Sentence two. Sentence three. Sentence four."
    chunks = split_text(text, chunk_size=30, chunk_overlap=5, strategy="sentence")
    assert len(chunks) >= 2
    joined = " ".join(chunks)
    for s in ["Sentence one.", "Sentence two.", "Sentence three.", "Sentence four."]:
        assert s in joined


def test_split_text_empty_string_returns_empty_list():
    assert split_text("", chunk_size=100, chunk_overlap=10) == []


def test_split_text_unknown_strategy_falls_back_to_character():
    text = "x" * 500
    chunks = split_text(text, chunk_size=100, chunk_overlap=20, strategy="bogus")
    assert chunks == split_text(text, chunk_size=100, chunk_overlap=20, strategy="character")


# ---------------------------------------------------------------------------
# embedder.py (network boundary mocked - see module docstring)
# ---------------------------------------------------------------------------


async def test_embed_text_returns_vector(fake_aembedding):
    vec = await embed_text("hello world")
    assert isinstance(vec, list)
    assert len(vec) == 64
    assert all(isinstance(x, float) for x in vec)


async def test_embed_texts_batch_returns_one_vector_per_input(fake_aembedding):
    vecs = await embed_texts(["a", "b", "c"])
    assert len(vecs) == 3


async def test_embed_text_wraps_failures_in_value_error(monkeypatch):
    import litellm

    async def _boom(*args, **kwargs):
        raise RuntimeError("simulated provider failure")

    monkeypatch.setattr(litellm, "aembedding", _boom)

    with pytest.raises(ValueError, match="Embedding failed"):
        await embed_text("hello")


# ---------------------------------------------------------------------------
# vectorstore.py
# ---------------------------------------------------------------------------


async def test_vectorstore_search_ranks_by_cosine_similarity(fake_aembedding):
    texts = ["cats are great pets", "dogs are loyal companions", "stock market rose today"]
    embeddings = await embed_texts(texts)

    store = VectorStore(kb_id="kb-animals")
    await store.add_chunks(texts, embeddings)

    results = await store.search("tell me about pet cats", top_k=3)
    assert results
    assert results[0]["text"] == "cats are great pets"
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


async def test_vectorstore_respects_top_k(fake_aembedding):
    texts = [f"document number {i} about widgets" for i in range(5)]
    embeddings = await embed_texts(texts)
    store = VectorStore(kb_id="kb-topk")
    await store.add_chunks(texts, embeddings)

    results = await store.search("widgets", top_k=2)
    assert len(results) == 2


async def test_vectorstore_score_threshold_filters_unrelated_results(fake_aembedding):
    store = VectorStore(kb_id="kb-threshold")
    texts = ["completely unrelated giraffe zoo content"]
    embeddings = await embed_texts(texts)
    await store.add_chunks(texts, embeddings)

    results = await store.search("quantum physics equations", top_k=5, score_threshold=0.99)
    assert results == []


async def test_vectorstore_search_on_empty_store_returns_empty_list(fake_aembedding):
    store = VectorStore(kb_id="kb-empty")
    results = await store.search("anything", top_k=5)
    assert results == []


def test_vectorstore_registry_roundtrip():
    store = VectorStore(kb_id="kb-registry")
    assert get_vectorstore("kb-registry") is None
    register_vectorstore("kb-registry", store)
    try:
        assert get_vectorstore("kb-registry") is store
    finally:
        unregister_vectorstore("kb-registry")
    assert get_vectorstore("kb-registry") is None


# ---------------------------------------------------------------------------
# Full pipeline, composed the same way rag_retriever.py composes them
# ---------------------------------------------------------------------------


async def test_rag_pipeline_end_to_end_retrieves_most_relevant_chunk(doc_path, fake_aembedding):
    """loader -> splitter -> embedder -> vectorstore -> search."""
    text = await load_document(doc_path, "md")
    chunks = split_text(text, chunk_size=200, chunk_overlap=40, strategy="character")
    assert len(chunks) > 1

    embeddings = await embed_texts(chunks)
    assert len(embeddings) == len(chunks)

    store = VectorStore(kb_id="handbook-kb")
    await store.add_chunks(chunks, embeddings)

    results = await store.search("How many vacation days do employees get?", top_k=3)

    assert results
    assert "vacation" in results[0]["text"].lower()


async def test_rag_retriever_node_handler_returns_formatted_context(doc_path, fake_aembedding):
    """Exercises the node handler exactly as the executor would call it."""
    text = await load_document(doc_path, "md")
    chunks = split_text(text, chunk_size=200, chunk_overlap=40, strategy="character")
    embeddings = await embed_texts(chunks)

    store = VectorStore(kb_id="kb-handler-test")
    await store.add_chunks(chunks, embeddings)
    register_vectorstore("kb-handler-test", store)

    try:
        ctx = ExecutionContext(
            run_id="r1", agent_id="a1", input_text="How many vacation days do employees get?"
        )
        output = await handle_rag_retriever(
            "node1",
            {"kb_id": "kb-handler-test", "top_k": 2, "score_threshold": 0.0},
            {},
            ctx,
        )
        assert "[Document 1" in output
        assert "vacation" in output.lower()
    finally:
        unregister_vectorstore("kb-handler-test")


async def test_rag_retriever_node_handler_missing_kb_returns_placeholder():
    ctx = ExecutionContext(run_id="r2", agent_id="a1", input_text="anything")
    output = await handle_rag_retriever("node1", {}, {}, ctx)
    assert output == "[No knowledge base configured]"


async def test_rag_retriever_node_handler_unknown_kb_returns_placeholder():
    ctx = ExecutionContext(run_id="r3", agent_id="a1", input_text="anything")
    output = await handle_rag_retriever("node1", {"kb_id": "does-not-exist"}, {}, ctx)
    assert "not found or empty" in output
