"""Text splitting/chunking strategies."""

import re


def split_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    strategy: str = "character",
) -> list[str]:
    """Split text into chunks using the specified strategy.

    Args:
        text: The text to split
        chunk_size: Target size for each chunk (in characters or tokens)
        chunk_overlap: Number of characters/tokens to overlap between chunks
        strategy: "character" or "sentence"

    Returns:
        List of text chunks
    """
    match strategy:
        case "character":
            return _split_by_character(text, chunk_size, chunk_overlap)
        case "sentence":
            return _split_by_sentence(text, chunk_size, chunk_overlap)
        case _:
            return _split_by_character(text, chunk_size, chunk_overlap)


def _split_by_character(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text by character count with overlap."""
    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        # Try to break at a sentence boundary
        if end < len(text):
            # Look for the last sentence ending in the overlap zone
            search_start = max(start + chunk_size - chunk_overlap, start)
            search_zone = text[search_start:end]

            # Look for sentence boundaries
            for sep in [". ", ".\n", "\n\n", "\n", " "]:
                last_sep = search_zone.rfind(sep)
                if last_sep > 0:
                    end = search_start + last_sep + len(sep)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # Move start, accounting for overlap
        start = end - chunk_overlap

        # Prevent infinite loop if overlap is >= chunk_size
        if start >= len(text):
            break
        if end >= len(text):
            break

    return chunks


def _split_by_sentence(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text by sentences, grouping into chunks of target size."""
    if not text:
        return []

    # Split into sentences
    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks = []
    current_chunk: list[str] = []
    current_size = 0

    for sentence in sentences:
        sentence_size = len(sentence)

        if current_size + sentence_size > chunk_size and current_chunk:
            # Save current chunk
            chunks.append(" ".join(current_chunk))

            # Handle overlap by keeping last few sentences
            overlap_sentences: list[str] = []
            overlap_size = 0
            for s in reversed(current_chunk):
                if overlap_size + len(s) > chunk_overlap:
                    break
                overlap_sentences.insert(0, s)
                overlap_size += len(s)

            current_chunk = overlap_sentences
            current_size = overlap_size

        current_chunk.append(sentence)
        current_size += sentence_size

    # Don't forget the last chunk
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks
