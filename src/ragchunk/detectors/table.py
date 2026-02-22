"""Detect markdown and ASCII tables in text."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# Markdown table: lines with pipes, at least header + separator + one row
_MD_TABLE_SEP = re.compile(r"^\|?[\s\-:]+\|[\s\-:|]+\|?\s*$")
_MD_TABLE_ROW = re.compile(r"^\|.+\|")

# ASCII table: lines with + and - forming borders
_ASCII_BORDER = re.compile(r"^\+[-=+]+\+\s*$")
_ASCII_ROW = re.compile(r"^\|.+\|\s*$")


def detect_table_blocks(text: str) -> list[tuple[int, int, str]]:
    """Detect table blocks in text.

    Supports:
    - Markdown pipe-delimited tables
    - ASCII box-drawing tables (+----|)

    Returns list of (start_offset, end_offset, block_type) tuples.
    """
    blocks: list[tuple[int, int, str]] = []
    blocks.extend(_detect_markdown_tables(text))
    blocks.extend(_detect_ascii_tables(text))

    # Deduplicate
    blocks.sort(key=lambda b: (b[0], -(b[1] - b[0])))
    result: list[tuple[int, int, str]] = []
    for block in blocks:
        if result and block[0] < result[-1][1]:
            if (block[1] - block[0]) > (result[-1][1] - result[-1][0]):
                result[-1] = block
        else:
            result.append(block)
    return result


def _detect_markdown_tables(text: str) -> list[tuple[int, int, str]]:
    """Detect markdown tables (pipe-delimited with separator row)."""
    blocks: list[tuple[int, int, str]] = []
    lines = text.split("\n")
    offset = 0
    offsets: list[int] = []
    for line in lines:
        offsets.append(offset)
        offset += len(line) + 1

    i = 0
    while i < len(lines):
        # Look for header + separator pattern
        if (
            i + 1 < len(lines)
            and _MD_TABLE_ROW.match(lines[i])
            and _MD_TABLE_SEP.match(lines[i + 1])
        ):
            table_start = offsets[i]
            j = i + 2
            while j < len(lines) and _MD_TABLE_ROW.match(lines[j]):
                j += 1
            table_end = offsets[j - 1] + len(lines[j - 1])
            if j - i >= 3:  # header + sep + at least 1 row
                blocks.append((table_start, table_end, "table:markdown"))
                logger.debug("Markdown table at %d-%d", table_start, table_end)
            i = j
        else:
            i += 1

    return blocks


def _detect_ascii_tables(text: str) -> list[tuple[int, int, str]]:
    """Detect ASCII box tables (+----+----+ borders)."""
    blocks: list[tuple[int, int, str]] = []
    lines = text.split("\n")
    offset = 0
    offsets: list[int] = []
    for line in lines:
        offsets.append(offset)
        offset += len(line) + 1

    i = 0
    while i < len(lines):
        if _ASCII_BORDER.match(lines[i]):
            table_start = offsets[i]
            j = i + 1
            while j < len(lines) and (_ASCII_BORDER.match(lines[j]) or _ASCII_ROW.match(lines[j])):
                j += 1
            # Must end with a border
            if j > i + 1 and _ASCII_BORDER.match(lines[j - 1]):
                table_end = offsets[j - 1] + len(lines[j - 1])
                blocks.append((table_start, table_end, "table:ascii"))
                logger.debug("ASCII table at %d-%d", table_start, table_end)
            i = j
        else:
            i += 1

    return blocks
