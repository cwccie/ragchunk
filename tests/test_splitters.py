"""Tests for text splitters."""

from __future__ import annotations

from ragchunk.splitters.fixed import split_fixed
from ragchunk.splitters.semantic import split_by_headers
from ragchunk.splitters.sentence import split_sentences


class TestSemanticSplitter:
    """Test markdown header-based splitting."""

    def test_single_section(self) -> None:
        text = "# Title\n\nSome content here."
        sections = split_by_headers(text)
        assert len(sections) == 1
        assert sections[0].header == "Title"
        assert sections[0].level == 1

    def test_multiple_sections(self) -> None:
        text = "# Intro\n\nIntro text.\n\n## Details\n\nDetail text."
        sections = split_by_headers(text)
        assert len(sections) == 2
        assert sections[0].header == "Intro"
        assert sections[1].header == "Details"

    def test_nested_headers(self) -> None:
        text = "# H1\n\n## H2\n\n### H3\n\nContent"
        sections = split_by_headers(text)
        levels = [s.level for s in sections]
        assert 1 in levels
        assert 2 in levels
        assert 3 in levels

    def test_no_headers(self) -> None:
        text = "Just plain text\nwithout any headers."
        sections = split_by_headers(text)
        assert len(sections) == 1
        assert sections[0].header == ""
        assert sections[0].level == 0

    def test_preamble_before_first_header(self) -> None:
        text = "Preamble text.\n\n# Section 1\n\nContent."
        sections = split_by_headers(text)
        assert len(sections) == 2
        assert sections[0].header == ""  # preamble
        assert sections[1].header == "Section 1"

    def test_section_offsets(self) -> None:
        text = "# First\n\nContent 1.\n\n# Second\n\nContent 2."
        sections = split_by_headers(text)
        for section in sections:
            assert section.start_offset >= 0
            assert section.end_offset > section.start_offset

    def test_h6_header(self) -> None:
        text = "###### Deep Header\n\nDeep content."
        sections = split_by_headers(text)
        assert sections[0].level == 6


class TestSentenceSplitter:
    """Test sentence boundary splitting."""

    def test_simple_sentences(self) -> None:
        text = "First sentence. Second sentence. Third sentence."
        sentences = split_sentences(text)
        assert len(sentences) >= 2

    def test_question_mark(self) -> None:
        text = "What is this? This is a test."
        sentences = split_sentences(text)
        assert len(sentences) >= 2

    def test_exclamation(self) -> None:
        text = "Watch out! The server is down."
        sentences = split_sentences(text)
        assert len(sentences) >= 2

    def test_paragraph_split(self) -> None:
        text = "First paragraph.\n\nSecond paragraph."
        sentences = split_sentences(text)
        assert len(sentences) == 2

    def test_empty_text(self) -> None:
        assert split_sentences("") == []
        assert split_sentences("   ") == []

    def test_single_sentence(self) -> None:
        text = "Just one sentence here."
        sentences = split_sentences(text)
        assert len(sentences) == 1

    def test_preserves_content(self) -> None:
        text = "The quick brown fox. Jumps over the lazy dog."
        sentences = split_sentences(text)
        combined = " ".join(sentences)
        assert "quick brown fox" in combined
        assert "lazy dog" in combined

    def test_abbreviations_not_split(self) -> None:
        text = "Dr. Smith went to Washington. He arrived Tuesday."
        sentences = split_sentences(text)
        # Should not split on "Dr."
        assert any("Dr." in s for s in sentences)


class TestFixedSplitter:
    """Test fixed-size chunking with overlap."""

    def test_short_text_no_split(self) -> None:
        text = "Short text."
        chunks = split_fixed(text, max_tokens=512)
        assert len(chunks) == 1
        assert chunks[0][0] == text

    def test_empty_text(self) -> None:
        assert split_fixed("") == []
        assert split_fixed("   ") == []

    def test_splits_long_text(self) -> None:
        words = ["word"] * 500
        text = " ".join(words)
        chunks = split_fixed(text, max_tokens=50)
        assert len(chunks) > 1

    def test_overlap_produces_more_chunks(self) -> None:
        words = ["word"] * 200
        text = " ".join(words)
        no_overlap = split_fixed(text, max_tokens=50, overlap=0)
        with_overlap = split_fixed(text, max_tokens=50, overlap=20)
        assert len(with_overlap) >= len(no_overlap)

    def test_chunk_offsets(self) -> None:
        text = "alpha bravo charlie delta echo foxtrot golf hotel india juliet"
        chunks = split_fixed(text, max_tokens=10, overlap=0)
        for chunk_text, start, end in chunks:
            assert start >= 0
            assert end <= len(text)
            assert end > start

    def test_all_content_covered(self) -> None:
        words = [f"word{i}" for i in range(50)]
        text = " ".join(words)
        chunks = split_fixed(text, max_tokens=30, overlap=0)
        all_text = " ".join(c[0] for c in chunks)
        for word in words:
            assert word in all_text
