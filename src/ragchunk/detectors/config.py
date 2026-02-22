"""Detect network configuration blocks (Cisco/JunOS style) and curly-brace config."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# Cisco IOS-style config patterns: lines starting with common keywords
_CISCO_KEYWORDS = re.compile(
    r"^(?:interface|router|ip route|access-list|line|hostname|enable|service|"
    r"no |logging|snmp-server|ntp|banner|vlan|spanning-tree|crypto|tunnel|"
    r"ip access-group|switchport|channel-group|standby)\b",
    re.IGNORECASE,
)

# JunOS-style: lines with { at the end or } alone
_JUNOS_OPEN = re.compile(r"^[\w\-\s]+\{\s*$")
_JUNOS_CLOSE = re.compile(r"^\s*\}\s*;?\s*$")

# Indented config lines (2+ spaces, common in network configs)
_INDENTED_CONFIG = re.compile(r"^ {1,4}\S")


def detect_config_blocks(text: str) -> list[tuple[int, int, str]]:
    """Detect configuration blocks in text.

    Looks for:
    - Cisco IOS-style configuration (keyword-prefixed lines)
    - JunOS-style curly-brace configuration blocks
    - Generic indented config sections

    Returns list of (start_offset, end_offset, block_type) tuples.
    """
    blocks: list[tuple[int, int, str]] = []

    # Detect JunOS / curly-brace blocks
    blocks.extend(_detect_curly_brace_blocks(text))

    # Detect Cisco-style config blocks
    blocks.extend(_detect_cisco_blocks(text))

    # Deduplicate overlapping blocks, preferring longer ones
    blocks = _deduplicate(blocks)
    blocks.sort(key=lambda b: b[0])
    return blocks


def _detect_curly_brace_blocks(text: str) -> list[tuple[int, int, str]]:
    """Detect curly-brace config blocks (JunOS, JSON-like config)."""
    blocks: list[tuple[int, int, str]] = []
    lines = text.split("\n")
    offset = 0
    depth = 0
    block_start = 0

    for line in lines:
        line_start = offset
        stripped = line.strip()

        if _JUNOS_OPEN.match(line) or stripped.endswith("{"):
            if depth == 0:
                block_start = line_start
            depth += 1
        if "}" in stripped and depth > 0:
            depth -= 1
            if depth == 0:
                block_end = line_start + len(line)
                blocks.append((block_start, block_end, "config:curly_brace"))
                logger.debug("Curly-brace config at %d-%d", block_start, block_end)

        offset = line_start + len(line) + 1

    return blocks


def _detect_cisco_blocks(text: str) -> list[tuple[int, int, str]]:
    """Detect Cisco IOS-style configuration blocks."""
    blocks: list[tuple[int, int, str]] = []
    lines = text.split("\n")
    offset = 0
    in_block = False
    block_start = 0
    consecutive_config = 0

    for line in lines:
        line_start = offset
        is_config = bool(_CISCO_KEYWORDS.match(line))
        is_indented = bool(_INDENTED_CONFIG.match(line)) and line.strip()
        is_blank = not line.strip()
        is_comment = line.strip().startswith("!")

        if is_config or (in_block and (is_indented or is_comment)):
            if not in_block:
                block_start = line_start
                in_block = True
                consecutive_config = 1
            else:
                consecutive_config += 1
        elif in_block and is_blank:
            # Allow single blank lines within config
            pass
        elif in_block:
            # End of config block
            if consecutive_config >= 2:
                block_end = line_start
                blocks.append((block_start, block_end, "config:cisco"))
                logger.debug("Cisco config at %d-%d", block_start, block_end)
            in_block = False
            consecutive_config = 0

        offset = line_start + len(line) + 1

    if in_block and consecutive_config >= 2:
        blocks.append((block_start, len(text), "config:cisco"))

    return blocks


def _deduplicate(blocks: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Remove overlapping blocks, keeping the longer one."""
    if not blocks:
        return blocks
    blocks.sort(key=lambda b: (b[0], -(b[1] - b[0])))
    result: list[tuple[int, int, str]] = []
    for block in blocks:
        if result and block[0] < result[-1][1]:
            # Overlapping — keep the longer one
            if (block[1] - block[0]) > (result[-1][1] - result[-1][0]):
                result[-1] = block
        else:
            result.append(block)
    return result
