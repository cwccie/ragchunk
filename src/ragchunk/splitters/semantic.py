"""Split text by markdown headers, preserving section hierarchy."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

_HEADER_PATTERN = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)


@dataclass
class Section:
    """A section of a document defined by a markdown header."""

    header: str
    level: int
    text: str
    start_offset: int
    end_offset: int


def split_by_headers(text: str) -> list[Section]:
    """Split text into sections based on markdown headers.

    Each section includes the header line and all content until the next
    header of equal or higher level (lower number).

    Returns a list of Section objects with header, level, text, and offsets.
    """
    matches = list(_HEADER_PATTERN.finditer(text))

    if not matches:
        # No headers found — return entire text as one section
        return [
            Section(
                header="",
                level=0,
                text=text,
                start_offset=0,
                end_offset=len(text),
            )
        ]

    sections: list[Section] = []

    # Content before first header
    if matches[0].start() > 0:
        preamble = text[: matches[0].start()].rstrip()
        if preamble.strip():
            sections.append(
                Section(
                    header="",
                    level=0,
                    text=preamble,
                    start_offset=0,
                    end_offset=len(preamble),
                )
            )

    for i, match in enumerate(matches):
        level = len(match.group(1))
        header = match.group(2).strip()
        start = match.start()

        if i + 1 < len(matches):
            end = matches[i + 1].start()
        else:
            end = len(text)

        section_text = text[start:end].rstrip()
        sections.append(
            Section(
                header=header,
                level=level,
                text=section_text,
                start_offset=start,
                end_offset=start + len(section_text),
            )
        )
        logger.debug(
            "Section [H%d] '%s' at %d-%d (%d chars)",
            level,
            header,
            start,
            end,
            len(section_text),
        )

    return sections
