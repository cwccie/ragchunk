"""CLI interface for ragchunk."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import click

from ragchunk.pipeline import ChunkingPipeline, PipelineConfig


@click.group()
@click.version_option(package_name="ragchunk")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging.")
def main(verbose: bool) -> None:
    """ragchunk — Domain-aware chunking for technical documentation."""
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(name)s %(levelname)s: %(message)s",
    )


@main.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--max-tokens", "-m", default=512, show_default=True, help="Max tokens per chunk.")
@click.option("--overlap", "-o", default=50, show_default=True, help="Overlap tokens.")
@click.option(
    "--output",
    "-O",
    default=None,
    type=click.Path(),
    help="Output file (JSON). Prints to stdout if not specified.",
)
@click.option("--config", "-c", default=None, type=click.Path(exists=True), help="YAML config.")
def chunk(
    file: str,
    max_tokens: int,
    overlap: int,
    output: str | None,
    config: str | None,
) -> None:
    """Chunk a document file into structured pieces."""
    filepath = Path(file)

    if config:
        pipeline_config = PipelineConfig.from_yaml(config)
    else:
        pipeline_config = PipelineConfig(
            max_tokens=max_tokens,
            overlap=overlap,
            source=str(filepath),
        )

    pipeline = ChunkingPipeline(pipeline_config)
    chunks = pipeline.process_file(filepath)

    result = json.dumps(
        [c.to_dict() for c in chunks],
        indent=2,
        ensure_ascii=False,
    )

    if output:
        out_path = Path(output)
        out_path.write_text(result, encoding="utf-8")
        click.echo(f"Wrote {len(chunks)} chunks to {out_path}")
    else:
        click.echo(result)


@main.command()
@click.argument("file", type=click.Path(exists=True))
def info(file: str) -> None:
    """Show document structure info without chunking."""
    from ragchunk.detectors import (
        detect_cli_blocks,
        detect_code_blocks,
        detect_config_blocks,
        detect_table_blocks,
    )
    from ragchunk.splitters.semantic import split_by_headers

    filepath = Path(file)
    text = filepath.read_text(encoding="utf-8")

    sections = split_by_headers(text)
    code_blocks = detect_code_blocks(text)
    config_blocks = detect_config_blocks(text)
    table_blocks = detect_table_blocks(text)
    cli_blocks = detect_cli_blocks(text)

    click.echo(f"File: {filepath}")
    click.echo(f"Size: {len(text)} chars, ~{len(text.split())} words")
    click.echo(f"Sections: {len(sections)}")
    click.echo(f"Code blocks: {len(code_blocks)}")
    click.echo(f"Config blocks: {len(config_blocks)}")
    click.echo(f"Table blocks: {len(table_blocks)}")
    click.echo(f"CLI output blocks: {len(cli_blocks)}")

    if sections:
        click.echo("\nSections:")
        for s in sections:
            prefix = "  " + "#" * s.level + " " if s.level > 0 else "  "
            label = s.header or "(preamble)"
            click.echo(f"{prefix}{label} ({len(s.text)} chars)")
