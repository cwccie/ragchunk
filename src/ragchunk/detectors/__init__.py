"""Detectors for identifying structured blocks in documents."""

from ragchunk.detectors.cli_output import detect_cli_blocks
from ragchunk.detectors.code import detect_code_blocks
from ragchunk.detectors.config import detect_config_blocks
from ragchunk.detectors.table import detect_table_blocks

__all__ = [
    "detect_code_blocks",
    "detect_config_blocks",
    "detect_table_blocks",
    "detect_cli_blocks",
]
