"""Detect CLI output blocks in text."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# CLI prompt patterns
_PROMPT_PATTERNS = [
    re.compile(r"^\$\s+\S"),  # $ command
    re.compile(r"^#\s+\S"),  # # command (root)
    re.compile(r"^>\s+\S"),  # > command (Windows/router)
    re.compile(r"^[\w@\-]+[#$>]\s"),  # user@host$ command
    re.compile(r"^[\w@\-]+\([\w\-]+\)#\s"),  # router(config)# command
    re.compile(r"^C:\\.*>\s"),  # Windows path prompt
    re.compile(r"^>>>"),  # Python REPL
    re.compile(r"^In \[\d+\]:"),  # IPython/Jupyter
]

# Output-like lines: indented or containing typical output patterns
_OUTPUT_LINE = re.compile(
    r"^(?:\s{2,}\S|"  # indented lines
    r"\s*\d+\s+\S|"  # numbered lines (show commands)
    r"\s*---)|"  # separator lines
    r"^\s*$",  # blank lines within output
    re.MULTILINE,
)


def detect_cli_blocks(text: str) -> list[tuple[int, int, str]]:
    """Detect CLI command + output blocks.

    Looks for lines starting with common prompt characters ($, #, >)
    followed by subsequent non-prompt lines treated as output.

    Returns list of (start_offset, end_offset, block_type) tuples.
    """
    blocks: list[tuple[int, int, str]] = []
    lines = text.split("\n")
    offset = 0
    offsets: list[int] = []
    for line in lines:
        offsets.append(offset)
        offset += len(line) + 1

    i = 0
    while i < len(lines):
        if _is_prompt_line(lines[i]):
            block_start = offsets[i]
            j = i + 1

            # Consume output lines (non-prompt, non-empty or blank within block)
            consecutive_blank = 0
            while j < len(lines):
                if _is_prompt_line(lines[j]):
                    # Another command — keep going as part of the same block
                    consecutive_blank = 0
                    j += 1
                elif not lines[j].strip():
                    consecutive_blank += 1
                    if consecutive_blank > 1:
                        break
                    j += 1
                elif _looks_like_output(lines[j]):
                    consecutive_blank = 0
                    j += 1
                else:
                    break

            # Trim trailing blank lines
            while j > i + 1 and not lines[j - 1].strip():
                j -= 1

            if j > i:
                block_end = offsets[j - 1] + len(lines[j - 1])
                blocks.append((block_start, block_end, "cli_output"))
                logger.debug("CLI output block at %d-%d", block_start, block_end)
            i = j
        else:
            i += 1

    return blocks


def _is_prompt_line(line: str) -> bool:
    """Check if a line looks like a CLI prompt."""
    return any(p.match(line) for p in _PROMPT_PATTERNS)


def _looks_like_output(line: str) -> bool:
    """Check if a line looks like command output."""
    stripped = line.strip()
    if not stripped:
        return True
    # Indented content
    if line.startswith("  ") or line.startswith("\t"):
        return True
    # Lines with typical output patterns
    if re.match(r"^\s*\d+", stripped):
        return True
    if stripped.startswith("---") or stripped.startswith("==="):
        return True
    # Lines that don't start with markdown headers or normal prose
    if not re.match(r"^[A-Z].*[.!?]\s*$", stripped):
        return True
    return False
