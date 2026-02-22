"""CLI smoke tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from ragchunk.cli import main


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def sample_file(tmp_path: Path) -> Path:
    doc = tmp_path / "sample.md"
    doc.write_text(
        "# Getting Started\n\n"
        "Install the package:\n\n"
        "```bash\npip install ragchunk\n```\n\n"
        "## Usage\n\n"
        "Import and use:\n\n"
        "```python\nfrom ragchunk import DocumentChunker\n```\n"
    )
    return doc


class TestCLI:
    """Test CLI commands."""

    def test_help(self, runner: CliRunner) -> None:
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "ragchunk" in result.output

    def test_chunk_help(self, runner: CliRunner) -> None:
        result = runner.invoke(main, ["chunk", "--help"])
        assert result.exit_code == 0
        assert "--max-tokens" in result.output

    def test_chunk_file(self, runner: CliRunner, sample_file: Path) -> None:
        result = runner.invoke(main, ["chunk", str(sample_file)])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert isinstance(parsed, list)
        assert len(parsed) >= 1

    def test_chunk_with_max_tokens(self, runner: CliRunner, sample_file: Path) -> None:
        result = runner.invoke(main, ["chunk", str(sample_file), "--max-tokens", "100"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert len(parsed) >= 1

    def test_chunk_output_file(self, runner: CliRunner, sample_file: Path, tmp_path: Path) -> None:
        output = tmp_path / "output.json"
        result = runner.invoke(main, ["chunk", str(sample_file), "--output", str(output)])
        assert result.exit_code == 0
        assert output.exists()
        parsed = json.loads(output.read_text())
        assert isinstance(parsed, list)

    def test_chunk_nonexistent_file(self, runner: CliRunner) -> None:
        result = runner.invoke(main, ["chunk", "/nonexistent/file.md"])
        assert result.exit_code != 0

    def test_info_command(self, runner: CliRunner, sample_file: Path) -> None:
        result = runner.invoke(main, ["info", str(sample_file)])
        assert result.exit_code == 0
        assert "File:" in result.output
        assert "Sections:" in result.output
        assert "Code blocks:" in result.output

    def test_verbose_flag(self, runner: CliRunner, sample_file: Path) -> None:
        result = runner.invoke(main, ["-v", "chunk", str(sample_file)])
        assert result.exit_code == 0

    def test_chunk_with_yaml_config(
        self, runner: CliRunner, sample_file: Path, tmp_path: Path
    ) -> None:
        config = tmp_path / "config.yaml"
        config.write_text("max_tokens: 200\noverlap: 20\n")
        result = runner.invoke(main, ["chunk", str(sample_file), "--config", str(config)])
        assert result.exit_code == 0

    def test_version(self, runner: CliRunner) -> None:
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output
