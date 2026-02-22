"""Tests for the ChunkingPipeline."""

from __future__ import annotations

import json
from pathlib import Path

from ragchunk.chunk import Chunk
from ragchunk.pipeline import ChunkingPipeline, PipelineConfig


class TestPipelineConfig:
    """Test pipeline configuration."""

    def test_default_config(self) -> None:
        config = PipelineConfig()
        assert config.max_tokens == 512
        assert config.overlap == 50
        assert config.detect_code is True
        assert config.detect_config is True
        assert config.detect_tables is True
        assert config.detect_cli is True

    def test_from_dict(self) -> None:
        data = {"max_tokens": 256, "overlap": 25, "source": "test.md"}
        config = PipelineConfig.from_dict(data)
        assert config.max_tokens == 256
        assert config.overlap == 25
        assert config.source == "test.md"

    def test_to_dict(self) -> None:
        config = PipelineConfig(max_tokens=128, source="file.md")
        d = config.to_dict()
        assert d["max_tokens"] == 128
        assert d["source"] == "file.md"

    def test_from_yaml(self, tmp_path: Path) -> None:
        yaml_content = "max_tokens: 300\noverlap: 30\nsource: yaml_test.md\n"
        yaml_file = tmp_path / "config.yaml"
        yaml_file.write_text(yaml_content)
        config = PipelineConfig.from_yaml(yaml_file)
        assert config.max_tokens == 300
        assert config.overlap == 30

    def test_from_dict_defaults(self) -> None:
        config = PipelineConfig.from_dict({})
        assert config.max_tokens == 512
        assert config.detect_code is True

    def test_custom_metadata(self) -> None:
        config = PipelineConfig(custom_metadata={"project": "test"})
        assert config.custom_metadata["project"] == "test"


class TestChunkingPipeline:
    """Test the full pipeline."""

    def test_basic_pipeline(self) -> None:
        pipeline = ChunkingPipeline()
        chunks = pipeline.process("Hello, world. This is a test.")
        assert len(chunks) >= 1
        assert chunks[0].text.strip()

    def test_pipeline_with_config(self) -> None:
        config = PipelineConfig(max_tokens=256, source="test")
        pipeline = ChunkingPipeline(config)
        chunks = pipeline.process("Some text for testing.")
        assert chunks[0].metadata["source"] == "test"

    def test_pipeline_enrichment(self) -> None:
        pipeline = ChunkingPipeline()
        chunks = pipeline.process("Hello world, this is a test document.")
        assert "word_count" in chunks[0].metadata
        assert "line_count" in chunks[0].metadata
        assert "char_count" in chunks[0].metadata

    def test_custom_enricher(self) -> None:
        def add_language(chunk: Chunk) -> Chunk:
            chunk.metadata["language"] = "en"
            return chunk

        pipeline = ChunkingPipeline()
        pipeline.add_enricher(add_language)
        chunks = pipeline.process("Test text.")
        assert chunks[0].metadata["language"] == "en"

    def test_pre_processor(self) -> None:
        def strip_comments(text: str) -> str:
            lines = text.split("\n")
            return "\n".join(ln for ln in lines if not ln.startswith("//"))

        pipeline = ChunkingPipeline()
        pipeline.add_pre_processor(strip_comments)
        chunks = pipeline.process("// comment\nReal content here.")
        all_text = " ".join(c.text for c in chunks)
        assert "// comment" not in all_text
        assert "Real content" in all_text

    def test_custom_metadata_applied(self) -> None:
        config = PipelineConfig(custom_metadata={"version": "1.0", "author": "test"})
        pipeline = ChunkingPipeline(config)
        chunks = pipeline.process("Some text.")
        assert chunks[0].metadata["version"] == "1.0"
        assert chunks[0].metadata["author"] == "test"

    def test_process_file(self, tmp_path: Path) -> None:
        doc = tmp_path / "test.md"
        doc.write_text("# Test\n\nHello world.")
        pipeline = ChunkingPipeline()
        chunks = pipeline.process_file(doc)
        assert len(chunks) >= 1
        assert str(doc) in chunks[0].metadata["source"]

    def test_to_json(self) -> None:
        pipeline = ChunkingPipeline()
        chunks = pipeline.process("Test document.")
        result = pipeline.to_json(chunks)
        parsed = json.loads(result)
        assert isinstance(parsed, list)
        assert len(parsed) >= 1
        assert "text" in parsed[0]
        assert "metadata" in parsed[0]

    def test_pipeline_chaining(self) -> None:
        pipeline = ChunkingPipeline()
        result = pipeline.add_enricher(lambda c: c).add_pre_processor(lambda t: t)
        # Should return self for chaining
        assert result is pipeline

    def test_pipeline_with_mixed_doc(self, mixed_technical_doc: str) -> None:
        config = PipelineConfig(max_tokens=150, source="handbook.md")
        pipeline = ChunkingPipeline(config)
        chunks = pipeline.process(mixed_technical_doc)
        assert len(chunks) >= 3
        types = {c.metadata.get("chunk_type") for c in chunks}
        assert len(types) >= 1

    def test_enrichment_disabled(self) -> None:
        config = PipelineConfig(enrich_metadata=False)
        pipeline = ChunkingPipeline(config)
        chunks = pipeline.process("Some text.")
        # word_count etc should NOT be added
        assert "word_count" not in chunks[0].metadata

    def test_empty_input(self) -> None:
        pipeline = ChunkingPipeline()
        chunks = pipeline.process("")
        assert chunks == []
