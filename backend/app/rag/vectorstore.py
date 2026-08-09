"""In-memory vector store with cosine similarity search."""

from typing import Any

import numpy as np


class VectorStore:
    """Simple in-memory vector store for RAG retrieval."""

    def __init__(self, kb_id: str, embedding_model: str = "text-embedding-3-small"):
        self.kb_id = kb_id
        self.embedding_model = embedding_model
        self.chunks: list[dict[str, Any]] = []  # {text, embedding, metadata}

    async def add_chunks(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """Add chunks with their embeddings to the store."""
        for i, (text, embedding) in enumerate(zip(texts, embeddings)):
            self.chunks.append(
                {
                    "text": text,
                    "embedding": np.array(embedding, dtype=np.float32),
                    "metadata": (metadatas or [{}])[i] if metadatas else {},
                }
            )

    async def search(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.0,
    ) -> list[dict[str, Any]]:
        """Search for similar chunks using cosine similarity."""
        if not self.chunks:
            return []

        # Embed the query
        from app.rag.embedder import embed_text

        query_embedding = await embed_text(query, self.embedding_model)
        query_vec = np.array(query_embedding, dtype=np.float32)

        # Calculate cosine similarity
        results = []
        for chunk in self.chunks:
            similarity = _cosine_similarity(query_vec, chunk["embedding"])
            if similarity >= score_threshold:
                results.append(
                    {
                        "text": chunk["text"],
                        "score": float(similarity),
                        "metadata": chunk["metadata"],
                    }
                )

        # Sort by score descending
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Calculate cosine similarity between two vectors."""
    dot_product = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot_product / (norm_a * norm_b))


# Global store for loaded vector stores (in production, use Redis or a proper cache)
_vectorstores: dict[str, VectorStore] = {}


def get_vectorstore(kb_id: str) -> VectorStore | None:
    """Get a loaded vector store for a knowledge base."""
    return _vectorstores.get(kb_id)


def register_vectorstore(kb_id: str, store: VectorStore) -> None:
    """Register a vector store."""
    _vectorstores[kb_id] = store


def unregister_vectorstore(kb_id: str) -> None:
    """Remove a vector store."""
    _vectorstores.pop(kb_id, None)
