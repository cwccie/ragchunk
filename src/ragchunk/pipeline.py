"""ChunkingPipeline — configurable pipeline for document chunking."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

from ragchunk.chunk import Chunk
from ragchunk.chunker import DocumentChunker

logger = logging.getLogger(__name__)


@dataclass
class PipelineConfig:
    """Configuration for the chunking pipeline."""

    max_tokens: int = 512
    overlap: int = 50
    source: str = ""
    detect_code: bool = True
    detect_config: bool = True
    detect_tables: bool = True
    detect_cli: bool = True
    enrich_metadata: bool = True
    custom_metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PipelineConfig:
        """Create config from a dictionary."""
        return cls(
            max_tokens=data.get("max_tokens", 512),
            overlap=data.get("overlap", 50),
            source=data.get("source", ""),
            detect_code=data.get("detect_code", True),
            detect_config=data.get("detect_config", True),
            detect_tables=data.get("detect_tables", True),
            detect_cli=data.get("detect_cli", True),
            enrich_metadata=data.get("enrich_metadata", True),
            custom_metadata=data.get("custom_metadata", {}),
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> PipelineConfig:
        """Load config from a YAML file."""
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls.from_dict(data or {})

    def to_dict(self) -> dict[str, Any]:
        """Serialize config to a dictionary."""
        return {
            "max_tokens": self.max_tokens,
            "overlap": self.overlap,
            "source": self.source,
            "detect_code": self.detect_code,
            "detect_config": self.detect_config,
            "detect_tables": self.detect_tables,
            "detect_cli": self.detect_cli,
            "enrich_metadata": self.enrich_metadata,
            "custom_metadata": self.custom_metadata,
        }


class ChunkingPipeline:
    """Configurable pipeline that chains detection, splitting, and metadata enrichment.

    Usage:
        pipeline = ChunkingPipeline(config)
        pipeline.add_enricher(my_enricher_fn)
        chunks = pipeline.process(text)
    """

    def __init__(self, config: PipelineConfig | None = None) -> None:
        """Initialize the pipeline.

        Args:
            config: Pipeline configuration. Uses defaults if not provided.
        """
        self.config = config or PipelineConfig()
        self._enrichers: list[Callable[[Chunk], Chunk]] = []
        self._pre_processors: list[Callable[[str], str]] = []

    def add_enricher(self, fn: Callable[[Chunk], Chunk]) -> ChunkingPipeline:
        """Add a metadata enrichment function.

        The function receives a Chunk and should return a (possibly modified) Chunk.
        """
        self._enrichers.append(fn)
        return self

    def add_pre_processor(self, fn: Callable[[str], str]) -> ChunkingPipeline:
        """Add a text pre-processing function.

        The function receives text and should return processed text.
        """
        self._pre_processors.append(fn)
        return self

    def process(self, text: str) -> list[Chunk]:
        """Process text through the full pipeline.

        Steps:
            1. Pre-processing
            2. Chunking (with detection and splitting)
            3. Metadata enrichment

        Args:
            text: The document text to process.

        Returns:
            List of enriched Chunk objects.
        """
        logger.info("Pipeline processing %d chars", len(text))

        # Step 1: Pre-processing
        for preprocessor in self._pre_processors:
            text = preprocessor(text)

        # Step 2: Chunking
        chunker = DocumentChunker(source=self.config.source)
        chunks = chunker.chunk(
            text,
            max_tokens=self.config.max_tokens,
            overlap=self.config.overlap,
        )

        # Step 3: Metadata enrichment
        if self.config.enrich_metadata:
            chunks = self._enrich(chunks)

        # Step 4: Add custom metadata
        if self.config.custom_metadata:
            for chunk in chunks:
                chunk.metadata.update(self.config.custom_metadata)

        logger.info("Pipeline produced %d chunks", len(chunks))
        return chunks

    def process_file(self, path: str | Path) -> list[Chunk]:
        """Process a file through the pipeline.

        Args:
            path: Path to the file to process.

        Returns:
            List of enriched Chunk objects.
        """
        filepath = Path(path)
        self.config.source = str(filepath)

        with open(filepath) as f:
            text = f.read()

        return self.process(text)

    def _enrich(self, chunks: list[Chunk]) -> list[Chunk]:
        """Apply all enricher functions to chunks."""
        enriched: list[Chunk] = []
        for chunk in chunks:
            for enricher in self._enrichers:
                chunk = enricher(chunk)
            # Default enrichment: word count, line count
            chunk.metadata.setdefault("word_count", len(chunk.text.split()))
            chunk.metadata.setdefault("line_count", chunk.text.count("\n") + 1)
            chunk.metadata.setdefault("char_count", len(chunk.text))
            enriched.append(chunk)
        return enriched

    def to_json(self, chunks: list[Chunk]) -> str:
        """Serialize chunks to JSON string."""
        return json.dumps(
            [c.to_dict() for c in chunks],
            indent=2,
            ensure_ascii=False,
        )
