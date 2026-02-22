"""Chunk dataclass for representing a piece of a document."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Chunk:
    """A single chunk of text extracted from a document.

    Attributes:
        text: The chunk content.
        metadata: Dictionary with source, section, chunk_index, chunk_type, etc.
        start_offset: Character offset where this chunk begins in the original document.
        end_offset: Character offset where this chunk ends in the original document.
        token_estimate: Estimated token count (word_count * 1.3 heuristic).
    """

    text: str
    metadata: dict[str, object] = field(default_factory=dict)
    start_offset: int = 0
    end_offset: int = 0
    token_estimate: int = 0

    def __post_init__(self) -> None:
        if self.token_estimate == 0 and self.text:
            self.token_estimate = estimate_tokens(self.text)

    def to_dict(self) -> dict[str, object]:
        """Serialize the chunk to a plain dictionary."""
        return {
            "text": self.text,
            "metadata": self.metadata,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "token_estimate": self.token_estimate,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Chunk:
        """Deserialize a chunk from a dictionary."""
        return cls(
            text=str(data.get("text", "")),
            metadata=dict(data.get("metadata", {})),  # type: ignore[arg-type]
            start_offset=int(data.get("start_offset", 0)),  # type: ignore[arg-type]
            end_offset=int(data.get("end_offset", 0)),  # type: ignore[arg-type]
            token_estimate=int(data.get("token_estimate", 0)),  # type: ignore[arg-type]
        )


def estimate_tokens(text: str) -> int:
    """Estimate token count using the word_count * 1.3 heuristic.

    This avoids requiring a tokenizer dependency while providing
    a reasonable approximation for English technical text.
    """
    word_count = len(text.split())
    return max(1, int(word_count * 1.3))
