"""Tests for block detectors."""

from __future__ import annotations

from ragchunk.detectors.cli_output import detect_cli_blocks
from ragchunk.detectors.code import detect_code_blocks
from ragchunk.detectors.config import detect_config_blocks
from ragchunk.detectors.table import detect_table_blocks


class TestCodeDetector:
    """Test fenced and indented code block detection."""

    def test_detect_fenced_backtick(self) -> None:
        text = "Some text\n\n```python\nprint('hello')\n```\n\nMore text"
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if b[2].startswith("fenced_code")]
        assert len(fenced) == 1
        assert "python" in fenced[0][2]

    def test_detect_fenced_tilde(self) -> None:
        text = "Before\n\n~~~\ncode here\n~~~\n\nAfter"
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if b[2].startswith("fenced_code")]
        assert len(fenced) == 1

    def test_detect_multiple_fenced(self) -> None:
        text = "```\nblock1\n```\n\ntext\n\n```\nblock2\n```"
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if b[2].startswith("fenced_code")]
        assert len(fenced) == 2

    def test_fenced_without_language(self) -> None:
        text = "```\nsome code\n```"
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if b[2] == "fenced_code"]
        assert len(fenced) == 1

    def test_fenced_with_language(self) -> None:
        text = "```yaml\nkey: value\n```"
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if "yaml" in b[2]]
        assert len(fenced) == 1

    def test_detect_indented_code(self) -> None:
        text = "Normal text.\n\n    indented code line 1\n    indented code line 2\n\nMore text."
        blocks = detect_code_blocks(text)
        indented = [b for b in blocks if b[2] == "indented_code"]
        assert len(indented) >= 1

    def test_no_code_blocks(self) -> None:
        text = "Just a plain paragraph\nwith no code at all."
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if b[2].startswith("fenced_code")]
        assert len(fenced) == 0

    def test_extracted_text_correct(self) -> None:
        text = "before\n```bash\necho hello\n```\nafter"
        blocks = detect_code_blocks(text)
        fenced = [b for b in blocks if b[2].startswith("fenced_code")]
        assert len(fenced) == 1
        start, end, _ = fenced[0]
        extracted = text[start:end]
        assert "echo hello" in extracted
        assert "before" not in extracted


class TestConfigDetector:
    """Test network configuration block detection."""

    def test_detect_cisco_interface(self) -> None:
        text = "interface GigabitEthernet0/0\n ip address 192.168.1.1 255.255.255.0\n no shutdown\n"
        blocks = detect_config_blocks(text)
        assert len(blocks) >= 1
        assert any("cisco" in b[2] for b in blocks)

    def test_detect_cisco_router(self) -> None:
        text = "router ospf 1\n network 10.0.0.0 0.0.0.255 area 0\n passive-interface default\n"
        blocks = detect_config_blocks(text)
        assert len(blocks) >= 1

    def test_detect_access_list(self) -> None:
        text = (
            "access-list 100 permit tcp any host 10.0.0.10 eq 443\n"
            "access-list 100 deny ip any any log\n"
        )
        blocks = detect_config_blocks(text)
        assert len(blocks) >= 1

    def test_detect_curly_brace_config(self) -> None:
        text = "firewall {\n    rule allow-ssh {\n        action accept;\n    }\n}"
        blocks = detect_config_blocks(text)
        curly = [b for b in blocks if "curly" in b[2]]
        assert len(curly) >= 1

    def test_no_config_in_prose(self) -> None:
        text = "This is a regular paragraph about networking concepts."
        blocks = detect_config_blocks(text)
        assert len(blocks) == 0

    def test_config_block_boundaries(self) -> None:
        text = (
            "Before config.\n\n"
            "interface Loopback0\n"
            " ip address 1.1.1.1 255.255.255.255\n"
            " no shutdown\n\n"
            "After config."
        )
        blocks = detect_config_blocks(text)
        assert len(blocks) >= 1
        start, end, _ = blocks[0]
        extracted = text[start:end]
        assert "interface Loopback0" in extracted
        assert "Before config" not in extracted


class TestTableDetector:
    """Test table detection."""

    def test_detect_markdown_table(self) -> None:
        text = "| Name  | Value |\n|-------|-------|\n| foo   | 42    |\n| bar   | 99    |\n"
        blocks = detect_table_blocks(text)
        md = [b for b in blocks if "markdown" in b[2]]
        assert len(md) == 1

    def test_detect_ascii_table(self) -> None:
        text = (
            "+-------+-------+\n"
            "| Name  | Value |\n"
            "+-------+-------+\n"
            "| foo   | 42    |\n"
            "+-------+-------+\n"
        )
        blocks = detect_table_blocks(text)
        ascii_t = [b for b in blocks if "ascii" in b[2]]
        assert len(ascii_t) == 1

    def test_markdown_table_needs_separator(self) -> None:
        text = "| just | pipes |\n| no | separator |\n"
        blocks = detect_table_blocks(text)
        md = [b for b in blocks if "markdown" in b[2]]
        assert len(md) == 0

    def test_markdown_table_full_content(self) -> None:
        text = (
            "Before.\n\n"
            "| Col1 | Col2 |\n"
            "|------|------|\n"
            "| a    | b    |\n"
            "| c    | d    |\n"
            "\nAfter."
        )
        blocks = detect_table_blocks(text)
        assert len(blocks) >= 1
        start, end, _ = blocks[0]
        extracted = text[start:end]
        assert "Col1" in extracted
        assert "| c" in extracted

    def test_no_tables(self) -> None:
        text = "This is just plain text\nwith no tables."
        blocks = detect_table_blocks(text)
        assert len(blocks) == 0

    def test_multiple_tables(self) -> None:
        text = "| A | B |\n|---|---|\n| 1 | 2 |\n\nSome text.\n\n| X | Y |\n|---|---|\n| 3 | 4 |\n"
        blocks = detect_table_blocks(text)
        assert len(blocks) == 2


class TestCLIOutputDetector:
    """Test CLI output block detection."""

    def test_detect_dollar_prompt(self) -> None:
        text = "$ ls -la\ntotal 42\ndrwxr-xr-x 2 user user 4096 Jan 1 00:00 ."
        blocks = detect_cli_blocks(text)
        assert len(blocks) >= 1

    def test_detect_hash_prompt(self) -> None:
        text = "# iptables -L\nChain INPUT (policy ACCEPT)\ntarget prot opt source"
        blocks = detect_cli_blocks(text)
        assert len(blocks) >= 1

    def test_detect_user_at_host_prompt(self) -> None:
        text = "user@server$ uptime\n 10:30:00 up 42 days"
        blocks = detect_cli_blocks(text)
        assert len(blocks) >= 1

    def test_detect_multiple_commands(self) -> None:
        text = "$ command1\noutput1\n\n$ command2\noutput2"
        blocks = detect_cli_blocks(text)
        assert len(blocks) >= 1

    def test_no_cli_in_prose(self) -> None:
        text = "This paragraph discusses command line usage in general terms."
        blocks = detect_cli_blocks(text)
        assert len(blocks) == 0

    def test_python_repl(self) -> None:
        text = ">>> print('hello')\nhello\n>>> 2 + 2\n4"
        blocks = detect_cli_blocks(text)
        assert len(blocks) >= 1

    def test_cli_block_content(self) -> None:
        text = "Before.\n\n$ echo hello\nhello\n\nAfter."
        blocks = detect_cli_blocks(text)
        assert len(blocks) >= 1
        start, end, _ = blocks[0]
        extracted = text[start:end]
        assert "echo hello" in extracted
