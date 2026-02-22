"""DocumentChunker — the main entry point for chunking text."""

from __future__ import annotations

import logging

from ragchunk.chunk import Chunk, estimate_tokens
from ragchunk.detectors.cli_output import detect_cli_blocks
from ragchunk.detectors.code import detect_code_blocks
from ragchunk.detectors.config import detect_config_blocks
from ragchunk.detectors.table import detect_table_blocks
from ragchunk.splitters.fixed import split_fixed
from ragchunk.splitters.semantic import split_by_headers
from ragchunk.splitters.sentence import split_sentences

logger = logging.getLogger(__name__)


class DocumentChunker:
    """Domain-aware document chunker for technical documentation.

    Respects document structure by never splitting mid-code-block,
    mid-table, or mid-config. Detects and preserves markdown headers
    for section metadata.

    Usage:
        chunker = DocumentChunker()
        chunks = chunker.chunk(text, max_tokens=512, overlap=50)
    """

    def __init__(self, source: str = "") -> None:
        """Initialize the chunker.

        Args:
            source: Optional source identifier for metadata (e.g., filename).
        """
        self.source = source

    def chunk(
        self,
        text: str,
        max_tokens: int = 512,
        overlap: int = 50,
    ) -> list[Chunk]:
        """Chunk text into domain-aware pieces.

        Args:
            text: The document text to chunk.
            max_tokens: Maximum estimated tokens per chunk.
            overlap: Overlap tokens between consecutive chunks.

        Returns:
            List of Chunk objects with text, metadata, and offsets.
        """
        if not text or not text.strip():
            return []

        logger.info(
            "Chunking %d chars (max_tokens=%d, overlap=%d)",
            len(text),
            max_tokens,
            overlap,
        )

        # Step 1: Detect all protected blocks
        protected = self._detect_protected_blocks(text)
        logger.debug("Found %d protected blocks", len(protected))

        # Step 2: Split by markdown headers into sections
        sections = split_by_headers(text)
        logger.debug("Found %d sections", len(sections))

        # Step 3: Process each section
        chunks: list[Chunk] = []
        chunk_index = 0

        for section in sections:
            section_chunks = self._chunk_section(
                section.text,
                section.header,
                section.level,
                section.start_offset,
                protected,
                max_tokens,
                overlap,
            )
            for c in section_chunks:
                c.metadata["chunk_index"] = chunk_index
                c.metadata["source"] = self.source
                chunks.append(c)
                chunk_index += 1

        logger.info("Produced %d chunks", len(chunks))
        return chunks

    def _detect_protected_blocks(self, text: str) -> list[tuple[int, int, str]]:
        """Detect all structural blocks that should not be split."""
        blocks: list[tuple[int, int, str]] = []
        blocks.extend(detect_code_blocks(text))
        blocks.extend(detect_config_blocks(text))
        blocks.extend(detect_table_blocks(text))
        blocks.extend(detect_cli_blocks(text))
        blocks.sort(key=lambda b: b[0])
        return blocks

    def _chunk_section(
        self,
        text: str,
        header: str,
        level: int,
        base_offset: int,
        protected: list[tuple[int, int, str]],
        max_tokens: int,
        overlap: int,
    ) -> list[Chunk]:
        """Chunk a single section, respecting protected blocks."""
        tokens = estimate_tokens(text)

        if tokens <= max_tokens:
            chunk_type = self._determine_chunk_type(text, base_offset, protected)
            return [
                Chunk(
                    text=text,
                    metadata={
                        "section": header,
                        "section_level": level,
                        "chunk_type": chunk_type,
                    },
                    start_offset=base_offset,
                    end_offset=base_offset + len(text),
                )
            ]

        # Section is too large — split it while preserving protected blocks
        return self._split_preserving_blocks(
            text, header, level, base_offset, protected, max_tokens, overlap
        )

    def _split_preserving_blocks(
        self,
        text: str,
        header: str,
        level: int,
        base_offset: int,
        protected: list[tuple[int, int, str]],
        max_tokens: int,
        overlap: int,
    ) -> list[Chunk]:
        """Split text while keeping protected blocks intact."""
        # Find protected blocks within this section
        section_end = base_offset + len(text)
        local_protected = [
            (max(s - base_offset, 0), min(e - base_offset, len(text)), t)
            for s, e, t in protected
            if s < section_end and e > base_offset
        ]

        # Build segments: alternating prose and protected blocks
        segments: list[tuple[str, int, str]] = []  # (text, offset, type)
        pos = 0

        for block_start, block_end, block_type in local_protected:
            if block_start < 0 or block_start >= len(text):
                continue

            # Prose before this block
            if pos < block_start:
                prose = text[pos:block_start]
                if prose.strip():
                    segments.append((prose, base_offset + pos, "prose"))

            # The protected block itself
            block_text = text[block_start:block_end]
            if block_text.strip():
                segments.append((block_text, base_offset + block_start, block_type))
            pos = block_end

        # Trailing prose
        if pos < len(text):
            trailing = text[pos:]
            if trailing.strip():
                segments.append((trailing, base_offset + pos, "prose"))

        if not segments:
            segments = [(text, base_offset, "prose")]

        # Convert segments to chunks
        chunks: list[Chunk] = []
        current_text = ""
        current_offset = base_offset

        for seg_text, seg_offset, seg_type in segments:
            seg_tokens = estimate_tokens(seg_text)

            if seg_type != "prose":
                # Protected block: flush current, then emit block as its own chunk
                if current_text.strip():
                    chunks.extend(
                        self._split_prose(
                            current_text,
                            header,
                            level,
                            current_offset,
                            max_tokens,
                            overlap,
                        )
                    )
                    current_text = ""

                if seg_tokens <= max_tokens:
                    chunks.append(
                        Chunk(
                            text=seg_text,
                            metadata={
                                "section": header,
                                "section_level": level,
                                "chunk_type": seg_type,
                            },
                            start_offset=seg_offset,
                            end_offset=seg_offset + len(seg_text),
                        )
                    )
                else:
                    # Protected block exceeds max — keep it intact anyway
                    # (better to have a large chunk than split code/config)
                    chunks.append(
                        Chunk(
                            text=seg_text,
                            metadata={
                                "section": header,
                                "section_level": level,
                                "chunk_type": seg_type,
                                "oversized": True,
                            },
                            start_offset=seg_offset,
                            end_offset=seg_offset + len(seg_text),
                        )
                    )
            else:
                # Prose: accumulate or split
                combined_tokens = estimate_tokens(current_text + seg_text)
                if combined_tokens <= max_tokens:
                    if not current_text:
                        current_offset = seg_offset
                    current_text += seg_text
                else:
                    if current_text.strip():
                        chunks.extend(
                            self._split_prose(
                                current_text,
                                header,
                                level,
                                current_offset,
                                max_tokens,
                                overlap,
                            )
                        )
                    current_text = seg_text
                    current_offset = seg_offset

        # Flush remaining prose
        if current_text.strip():
            chunks.extend(
                self._split_prose(
                    current_text,
                    header,
                    level,
                    current_offset,
                    max_tokens,
                    overlap,
                )
            )

        return chunks

    def _split_prose(
        self,
        text: str,
        header: str,
        level: int,
        base_offset: int,
        max_tokens: int,
        overlap: int,
    ) -> list[Chunk]:
        """Split prose text using sentence boundaries, falling back to fixed."""
        sentences = split_sentences(text)

        if len(sentences) <= 1:
            # Can't split by sentences — use fixed splitting
            fixed_chunks = split_fixed(text, max_tokens, overlap)
            return [
                Chunk(
                    text=ct,
                    metadata={
                        "section": header,
                        "section_level": level,
                        "chunk_type": "prose",
                    },
                    start_offset=base_offset + so,
                    end_offset=base_offset + eo,
                )
                for ct, so, eo in fixed_chunks
            ]

        # Group sentences into chunks that fit within max_tokens
        chunks: list[Chunk] = []
        current_sentences: list[str] = []
        current_tokens = 0

        for sentence in sentences:
            sent_tokens = estimate_tokens(sentence)

            if current_tokens + sent_tokens > max_tokens and current_sentences:
                chunk_text = " ".join(current_sentences)
                start = text.find(current_sentences[0])
                chunks.append(
                    Chunk(
                        text=chunk_text,
                        metadata={
                            "section": header,
                            "section_level": level,
                            "chunk_type": "prose",
                        },
                        start_offset=base_offset + max(0, start),
                        end_offset=base_offset + max(0, start) + len(chunk_text),
                    )
                )

                # Apply overlap: keep last few sentences
                overlap_sentences: list[str] = []
                overlap_tokens = 0
                for s in reversed(current_sentences):
                    st = estimate_tokens(s)
                    if overlap_tokens + st <= overlap:
                        overlap_sentences.insert(0, s)
                        overlap_tokens += st
                    else:
                        break
                current_sentences = overlap_sentences
                current_tokens = overlap_tokens

            current_sentences.append(sentence)
            current_tokens += sent_tokens

        if current_sentences:
            chunk_text = " ".join(current_sentences)
            start = text.find(current_sentences[0])
            chunks.append(
                Chunk(
                    text=chunk_text,
                    metadata={
                        "section": header,
                        "section_level": level,
                        "chunk_type": "prose",
                    },
                    start_offset=base_offset + max(0, start),
                    end_offset=base_offset + max(0, start) + len(chunk_text),
                )
            )

        return chunks

    def _determine_chunk_type(
        self,
        text: str,
        base_offset: int,
        protected: list[tuple[int, int, str]],
    ) -> str:
        """Determine the primary type of a chunk based on protected block coverage."""
        section_end = base_offset + len(text)
        for start, end, block_type in protected:
            if start <= base_offset and end >= section_end:
                return block_type
            # If a protected block covers most of the chunk
            overlap = min(end, section_end) - max(start, base_offset)
            if overlap > 0 and overlap > len(text) * 0.5:
                return block_type
        return "prose"
