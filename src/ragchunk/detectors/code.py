"""Detect fenced and indented code blocks in text."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# Fenced code blocks: ``` or ~~~, optionally with a language specifier
_FENCE_PATTERN = re.compile(
    r"^(?P<fence>`{3,}|~{3,})(?P<lang>[^\n]*)\n(?P<body>.*?)^(?P=fence)\s*$",
    re.MULTILINE | re.DOTALL,
)

# Indented code blocks: 4+ spaces or tab at start of line, consecutive lines
_INDENTED_LINE = re.compile(r"^(?:    |\t)\S", re.MULTILINE)


def detect_code_blocks(text: str) -> list[tuple[int, int, str]]:
    """Detect code blocks in text.

    Returns a list of (start_offset, end_offset, block_type) tuples.
    block_type is 'fenced_code' or 'indented_code'.
    """
    blocks: list[tuple[int, int, str]] = []

    # Fenced code blocks
    for match in _FENCE_PATTERN.finditer(text):
        start = match.start()
        end = match.end()
        lang = match.group("lang").strip()
        block_type = f"fenced_code:{lang}" if lang else "fenced_code"
        blocks.append((start, end, block_type))
        logger.debug("Fenced code block at %d-%d (%s)", start, end, block_type)

    # Indented code blocks (only regions not already inside a fenced block)
    fenced_ranges = set()
    for start, end, _ in blocks:
        for i in range(start, end):
            fenced_ranges.add(i)

    lines = text.split("\n")
    offset = 0
    in_block = False
    block_start = 0

    for line in lines:
        line_start = offset
        line_end = offset + len(line)
        has_content = line.startswith("    ") or line.startswith("\t")
        is_indented = bool(line) and has_content and line.strip()
        is_blank = not line.strip()
        in_fenced = line_start in fenced_ranges

        if not in_fenced and is_indented and not in_block:
            in_block = True
            block_start = line_start
        elif in_block and not is_indented and not is_blank:
            # End of indented block
            block_end = offset  # end at previous newline
            if block_end > block_start:
                blocks.append((block_start, block_end, "indented_code"))
                logger.debug("Indented code block at %d-%d", block_start, block_end)
            in_block = False

        offset = line_end + 1  # +1 for newline

    # Close any trailing indented block
    if in_block:
        blocks.append((block_start, len(text), "indented_code"))

    blocks.sort(key=lambda b: b[0])
    return blocks
