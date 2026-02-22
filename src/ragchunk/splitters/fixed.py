"""Fixed-size chunking with overlap as a fallback strategy."""

from __future__ import annotations

import logging

from ragchunk.chunk import estimate_tokens

logger = logging.getLogger(__name__)


def split_fixed(
    text: str,
    max_tokens: int = 512,
    overlap: int = 50,
) -> list[tuple[str, int, int]]:
    """Split text into fixed-size chunks with token overlap.

    This is the fallback splitter used when no structural boundaries
    can be found. It splits on word boundaries to avoid mid-word cuts.

    Args:
        text: The text to split.
        max_tokens: Maximum estimated tokens per chunk.
        overlap: Number of overlap tokens between consecutive chunks.

    Returns:
        List of (chunk_text, start_offset, end_offset) tuples.
    """
    if not text.strip():
        return []

    if estimate_tokens(text) <= max_tokens:
        return [(text, 0, len(text))]

    words = text.split()
    chunks: list[tuple[str, int, int]] = []

    # Convert max_tokens to approximate word count
    max_words = max(1, int(max_tokens / 1.3))
    overlap_words = max(0, int(overlap / 1.3))

    i = 0
    while i < len(words):
        end = min(i + max_words, len(words))
        chunk_words = words[i:end]
        chunk_text = " ".join(chunk_words)

        # Calculate offsets in original text
        start_offset = _find_word_offset(text, words, i)
        end_offset = _find_word_end_offset(text, words, end - 1)

        chunks.append((chunk_text, start_offset, end_offset))

        # Advance by max_words - overlap_words
        step = max(1, max_words - overlap_words)
        i += step

    logger.debug("Fixed split: %d chunks from %d words", len(chunks), len(words))
    return chunks


def _find_word_offset(text: str, words: list[str], word_index: int) -> int:
    """Find the character offset of the nth word in text."""
    offset = 0
    for idx in range(word_index):
        pos = text.find(words[idx], offset)
        if pos >= 0:
            offset = pos + len(words[idx])
    pos = text.find(words[word_index], offset)
    return max(0, pos)


def _find_word_end_offset(text: str, words: list[str], word_index: int) -> int:
    """Find the end character offset of the nth word in text."""
    offset = 0
    for idx in range(word_index + 1):
        pos = text.find(words[idx], offset)
        if pos >= 0:
            offset = pos + len(words[idx])
    return min(offset, len(text))
