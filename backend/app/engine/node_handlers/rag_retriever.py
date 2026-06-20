"""RAG Retriever node handler."""

from typing import Any

from app.engine.context import ExecutionContext


async def handle_rag_retriever(
    node_id: str,
    node_data: dict[str, Any],
    input_data: dict[str, Any],
    context: ExecutionContext,
) -> str:
    """Retrieve relevant context from a knowledge base.

    Node data format:
        {
            "kb_id": "uuid-of-knowledge-base",
            "top_k": 5,
            "score_threshold": 0.7
        }

    Returns the retrieved context as a string.
    """
    kb_id = node_data.get("kb_id")
    top_k = node_data.get("top_k", 5)
    score_threshold = node_data.get("score_threshold", 0.7)

    # Get the query
    query = input_data.get("query") or input_data.get("input") or context.input_text

    if not kb_id:
        return "[No knowledge base configured]"

    # Import here to avoid circular imports
    from app.rag.vectorstore import get_vectorstore

    vectorstore = get_vectorstore(kb_id)
    if not vectorstore:
        return f"[Knowledge base {kb_id} not found or empty]"

    # Perform retrieval
    results = await vectorstore.search(str(query), top_k=top_k, score_threshold=score_threshold)

    if not results:
        return "[No relevant documents found]"

    # Format results as context
    context_parts = []
    for i, result in enumerate(results, 1):
        context_parts.append(f"[Document {i} (relevance: {result['score']:.2f})]\n{result['text']}")

    return "\n\n".join(context_parts)
