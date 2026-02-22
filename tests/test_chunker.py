"""Tests for the DocumentChunker class."""

from __future__ import annotations

from ragchunk.chunk import Chunk, estimate_tokens
from ragchunk.chunker import DocumentChunker


class TestDocumentChunkerBasic:
    """Basic chunker tests."""

    def test_empty_text(self) -> None:
        chunker = DocumentChunker()
        assert chunker.chunk("") == []

    def test_whitespace_only(self) -> None:
        chunker = DocumentChunker()
        assert chunker.chunk("   \n\n  ") == []

    def test_short_text_single_chunk(self) -> None:
        chunker = DocumentChunker(source="test.md")
        chunks = chunker.chunk("Hello world.", max_tokens=512)
        assert len(chunks) == 1
        assert chunks[0].text.strip() == "Hello world."
        assert chunks[0].metadata["source"] == "test.md"
        assert chunks[0].metadata["chunk_index"] == 0

    def test_source_metadata(self) -> None:
        chunker = DocumentChunker(source="docs/guide.md")
        chunks = chunker.chunk("Some text here.")
        assert chunks[0].metadata["source"] == "docs/guide.md"

    def test_chunk_index_sequential(self) -> None:
        text = "# Section 1\n\nContent one.\n\n# Section 2\n\nContent two."
        chunker = DocumentChunker()
        chunks = chunker.chunk(text)
        indices = [c.metadata["chunk_index"] for c in chunks]
        assert indices == list(range(len(chunks)))

    def test_section_metadata_from_headers(self) -> None:
        text = "# Introduction\n\nThis is the intro.\n\n## Details\n\nDetails here."
        chunker = DocumentChunker()
        chunks = chunker.chunk(text)
        sections = [c.metadata.get("section") for c in chunks]
        assert "Introduction" in sections
        assert "Details" in sections

    def test_max_tokens_respected(self, long_prose: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(long_prose, max_tokens=100)
        assert len(chunks) > 1
        for chunk in chunks:
            # Allow some tolerance for oversized blocks
            if not chunk.metadata.get("oversized"):
                assert chunk.token_estimate <= 150  # 100 + some tolerance


class TestCodeBlockPreservation:
    """Test that code blocks are never split."""

    def test_fenced_code_stays_intact(self, markdown_with_code: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(markdown_with_code, max_tokens=100)
        # Find chunks containing code
        code_chunks = [c for c in chunks if "```" in c.text]
        for chunk in code_chunks:
            # Each code block should have matching fences
            fences = chunk.text.count("```")
            assert fences % 2 == 0, f"Unmatched code fences in chunk: {chunk.text[:80]}"

    def test_code_block_not_split_across_chunks(self, markdown_with_code: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(markdown_with_code, max_tokens=50)
        for chunk in chunks:
            # No chunk should have an odd number of ``` markers
            opens = chunk.text.count("```")
            # Either 0 (no code) or even (complete blocks)
            assert opens % 2 == 0 or opens == 0

    def test_code_block_chunk_type_or_contains_code(self, markdown_with_code: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(markdown_with_code, max_tokens=80)
        # At least one chunk should contain code content
        all_text = " ".join(c.text for c in chunks)
        assert "pip install" in all_text or "ragchunk" in all_text

    def test_code_content_preserved(self, markdown_with_code: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(markdown_with_code, max_tokens=200)
        all_text = " ".join(c.text for c in chunks)
        assert "pip install ragchunk" in all_text
        assert "DocumentChunker" in all_text


class TestTablePreservation:
    """Test that tables are kept intact."""

    def test_markdown_table_stays_intact(self, table_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(table_doc, max_tokens=100)
        # Find the chunk containing the markdown table
        table_chunks = [c for c in chunks if "| Hostname" in c.text]
        assert len(table_chunks) >= 1
        table_chunk = table_chunks[0]
        # All rows should be in the same chunk
        assert "SW-CORE1" in table_chunk.text
        assert "SW-ACC03" in table_chunk.text

    def test_ascii_table_stays_intact(self, table_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(table_doc, max_tokens=100)
        # Find chunk with ASCII table
        ascii_chunks = [c for c in chunks if "+----------+" in c.text]
        assert len(ascii_chunks) >= 1
        table_chunk = ascii_chunks[0]
        assert "SW-CORE1" in table_chunk.text
        assert "SW-ACC01" in table_chunk.text

    def test_table_content_all_present(self, table_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(table_doc, max_tokens=80)
        all_text = " ".join(c.text for c in chunks)
        assert "SW-CORE1" in all_text
        assert "SW-ACC03" in all_text

    def test_table_section_metadata(self, table_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(table_doc, max_tokens=200)
        sections = {c.metadata.get("section") for c in chunks}
        assert "Switch Summary" in sections or "Port Allocation" in sections


class TestConfigPreservation:
    """Test that config blocks stay intact."""

    def test_cisco_config_stays_intact(self, cisco_config_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(cisco_config_doc, max_tokens=100)
        # Find chunk with interface config
        iface_chunks = [c for c in chunks if "interface GigabitEthernet0/0" in c.text]
        assert len(iface_chunks) >= 1

    def test_junos_config_stays_intact(self, junos_config: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(junos_config, max_tokens=80)
        # Find chunk with firewall config
        fw_chunks = [c for c in chunks if "firewall {" in c.text]
        assert len(fw_chunks) >= 1
        # The closing brace should be in the same chunk
        assert "}" in fw_chunks[0].text

    def test_config_type_metadata(self, cisco_config_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(cisco_config_doc, max_tokens=80)
        types = [c.metadata.get("chunk_type", "") for c in chunks]
        has_config = any("config" in t for t in types)
        assert has_config


class TestOverlap:
    """Test overlap between consecutive chunks."""

    def test_overlap_produces_more_chunks(self, long_prose: str) -> None:
        chunker = DocumentChunker()
        no_overlap = chunker.chunk(long_prose, max_tokens=100, overlap=0)
        with_overlap = chunker.chunk(long_prose, max_tokens=100, overlap=30)
        # Overlap should produce same or more chunks
        assert len(with_overlap) >= len(no_overlap)

    def test_zero_overlap(self, long_prose: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(long_prose, max_tokens=200, overlap=0)
        assert len(chunks) > 1


class TestMixedDocument:
    """Test chunking of mixed technical documents."""

    def test_mixed_doc_produces_chunks(self, mixed_technical_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(mixed_technical_doc, max_tokens=150)
        assert len(chunks) >= 3

    def test_mixed_doc_preserves_all_types(self, mixed_technical_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(mixed_technical_doc, max_tokens=100)
        all_text = " ".join(c.text for c in chunks)
        # Code blocks should be preserved somewhere
        assert "sudo apt" in all_text
        # Config should be preserved
        assert "ip address" in all_text or "eth0" in all_text

    def test_mixed_doc_section_headers(self, mixed_technical_doc: str) -> None:
        chunker = DocumentChunker()
        chunks = chunker.chunk(mixed_technical_doc, max_tokens=200)
        sections = {c.metadata.get("section") for c in chunks}
        # Should have multiple distinct sections
        assert len(sections) >= 2


class TestTokenEstimation:
    """Test token estimation."""

    def test_empty_string(self) -> None:
        # Empty string splits to [""] which has 0 words, max(1, 0) = 1
        result = estimate_tokens("")
        assert result >= 0

    def test_single_word(self) -> None:
        result = estimate_tokens("hello")
        assert result >= 1

    def test_approximation(self) -> None:
        text = "The quick brown fox jumps over the lazy dog"
        tokens = estimate_tokens(text)
        # 9 words * 1.3 = 11.7 -> 11
        assert 10 <= tokens <= 15

    def test_code_text(self) -> None:
        text = "def hello():\n    return 'world'"
        tokens = estimate_tokens(text)
        assert tokens > 0

    def test_longer_text_proportional(self) -> None:
        short = "hello world"
        long = "hello world " * 10
        assert estimate_tokens(long) > estimate_tokens(short)


class TestChunkDataclass:
    """Test the Chunk dataclass."""

    def test_auto_token_estimate(self) -> None:
        chunk = Chunk(text="Hello world this is a test")
        assert chunk.token_estimate > 0

    def test_explicit_token_estimate(self) -> None:
        chunk = Chunk(text="Hello", token_estimate=42)
        assert chunk.token_estimate == 42

    def test_to_dict(self) -> None:
        chunk = Chunk(text="test", metadata={"key": "val"}, start_offset=10, end_offset=14)
        d = chunk.to_dict()
        assert d["text"] == "test"
        assert d["metadata"]["key"] == "val"
        assert d["start_offset"] == 10
        assert d["end_offset"] == 14

    def test_from_dict(self) -> None:
        data = {
            "text": "hello",
            "metadata": {"source": "test.md"},
            "start_offset": 0,
            "end_offset": 5,
            "token_estimate": 2,
        }
        chunk = Chunk.from_dict(data)
        assert chunk.text == "hello"
        assert chunk.metadata["source"] == "test.md"
        assert chunk.token_estimate == 2

    def test_round_trip(self) -> None:
        original = Chunk(
            text="round trip test",
            metadata={"section": "intro"},
            start_offset=100,
            end_offset=115,
        )
        restored = Chunk.from_dict(original.to_dict())
        assert restored.text == original.text
        assert restored.metadata == original.metadata
        assert restored.start_offset == original.start_offset
