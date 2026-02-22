"""Split text on sentence boundaries."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# Paragraph boundary: two or more newlines
_PARAGRAPH_BOUNDARY = re.compile(r"\n\s*\n")

# Common abbreviations that should NOT end a sentence
_ABBREVIATIONS = frozenset(
    {
        "mr",
        "mrs",
        "ms",
        "dr",
        "prof",
        "sr",
        "jr",
        "vs",
        "etc",
        "fig",
        "eq",
        "approx",
        "inc",
        "ltd",
        "co",
        "st",
        "ave",
        "blvd",
        "dept",
        "est",
        "govt",
        "inst",
    }
)


def split_sentences(text: str) -> list[str]:
    """Split text into sentences at sentence boundaries.

    Uses a character-scanning approach that handles common abbreviations.
    Also splits on paragraph boundaries (double newlines).

    Returns a list of sentence strings.
    """
    if not text.strip():
        return []

    # First split on paragraph boundaries
    paragraphs = _PARAGRAPH_BOUNDARY.split(text)

    sentences: list[str] = []
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        # Split paragraph into sentences
        para_sentences = _split_paragraph(para)
        sentences.extend(para_sentences)

    logger.debug("Split text into %d sentences", len(sentences))
    return sentences


def _split_paragraph(text: str) -> list[str]:
    """Split a single paragraph into sentences."""
    sentences: list[str] = []
    current: list[str] = []
    words = text.split()

    for i, word in enumerate(words):
        current.append(word)

        # Check if this word ends a sentence
        if word and word[-1] in ".!?" and i < len(words) - 1:
            # Check next word starts with uppercase (new sentence)
            next_word = words[i + 1]
            if next_word and next_word[0].isupper():
                # Check this isn't an abbreviation
                bare = word.rstrip(".!?").lower()
                if bare not in _ABBREVIATIONS:
                    sentence = " ".join(current)
                    sentences.append(sentence)
                    current = []

    # Don't forget the last sentence
    if current:
        sentence = " ".join(current)
        if sentence.strip():
            sentences.append(sentence)

    return sentences
