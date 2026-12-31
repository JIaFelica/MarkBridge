"""Automated tests for MarkBridge conversion and CLI behavior."""

from __future__ import annotations

from pathlib import Path

import pytest
import json

from markbridge.adapt import UnsupportedConstructError
from markbridge.cli import main
from markbridge.diagnostics import ConversionReport
from markbridge.pipeline import PANDOC_VERSION, convert, parse_to_ast

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_parse_ast_contains_blocks():
    """The parsed AST must contain non-empty top-level blocks."""
    text = (FIXTURES / "commonmark_basic.md").read_text(encoding="utf-8")
    _, ast, report = convert(text, "commonmark", "commonmark")

    assert ast["blocks"], "AST blocks should not be empty."
    assert report.statistics["source_block_count"] == len(ast["blocks"])


def test_round_trip_preserves_heading_text():
    """A heading survives the parse -> write round trip."""
    text = "# Demo Title\n\nSome body text.\n"
    output, _, report = convert(text, "commonmark", "commonmark")

    assert "Demo Title" in output
    assert report.statistics["source_block_count"] >= 1


def test_report_records_pandoc_version_and_profiles():
    """Report metadata records version and profiles."""
    text = "# Sample\n"
    _, _, report = convert(text, "gfm", "commonmark")
    summary = report.summary()

    assert summary["pandoc_version"] == PANDOC_VERSION
    assert summary["source_profile"] == "gfm"
    assert summary["target_profile"] == "commonmark"
    assert summary["event_counts"].get("info", 0) >= 1


def test_unknown_profile_raises():
    """An unsupported profile must raise ValueError."""
    with pytest.raises(ValueError):
        convert("# X\n", "markdown-it", "commonmark")


def test_cli_end_to_end(tmp_path: Path, capsys):
    """CLI writes the output file and prints the report."""
    input_file = tmp_path / "input.md"
    output_file = tmp_path / "output.md"

    input_file.write_text("# CLI Demo\n\nBody paragraph.\n", encoding="utf-8")

    exit_code = main(
        [
            str(input_file),
            str(output_file),
            "--from",
            "commonmark",
            "--to",
            "commonmark",
        ]
    )

    assert exit_code == 0
    assert output_file.exists()
    assert "CLI Demo" in output_file.read_text(encoding="utf-8")

    printed = capsys.readouterr().out
    assert PANDOC_VERSION in printed


def test_strikethrough_fallback_keeps_text_and_records_loss():
    """Fallback keeps text and records strikethrough loss metadata."""
    text = "This is ~~removed~~ content.\n"
    output, _, report = convert(text, "gfm", "commonmark", policy="fallback")

    assert "<s>" not in output
    assert "removed" in output

    events = [e for e in report.events if e.rule == "strikethrough"]
    assert len(events) == 1
    assert events[0].level == "loss"
    assert events[0].location.startswith("$")
    assert events[0].source_syntax == "~~text~~"
    assert events[0].target_representation == "plain text"


def test_strikethrough_strict_raises():
    """Strict mode rejects strikethrough."""
    text = "~~cannot preserve~~\n"

    with pytest.raises(UnsupportedConstructError):
        convert(text, "gfm", "commonmark", policy="strict")


def test_strikethrough_inside_code_block_is_untouched():
    """Strikethrough markers inside code are literal content."""
    text = "```\n~~not struck~~\n```\n"
    output, _, report = convert(text, "gfm", "commonmark", policy="fallback")

    assert "~~not struck~~" in output
    assert not [e for e in report.events if e.rule == "strikethrough"]


def test_unknown_policy_raises():
    """An unimplemented policy name must not be silently accepted."""
    with pytest.raises(ValueError):
        convert("# X\n", "gfm", "commonmark", policy="approximate")


def test_cli_strict_exits_three_and_writes_no_file(tmp_path: Path):
    """Strict CLI rejection returns 3 and creates no output file."""
    input_file = tmp_path / "input.md"
    output_file = tmp_path / "output.md"
    input_file.write_text("~~strict case~~\n", encoding="utf-8")

    exit_code = main(
        [
            str(input_file),
            str(output_file),
            "--policy",
            "strict",
        ]
    )

    assert exit_code == 3
    assert not output_file.exists()


def test_checked_task_fallback_records_loss():
    """Checked tasks keep the literal marker and record loss."""
    text = "- [x] Done\n"
    output, _, report = convert(text, "gfm", "commonmark", policy="fallback")

    assert "\u2612" in output
    assert "- [x]" not in output

    events = [e for e in report.events if e.rule == "task_list"]
    assert len(events) == 1
    assert events[0].level == "loss"
    assert events[0].location.startswith("$")
    assert events[0].source_syntax == "- [x] task"


def test_unchecked_task_fallback_records_loss():
    """Unchecked tasks keep the literal marker and record loss."""
    text = "- [ ] Todo\n"
    output, _, report = convert(text, "gfm", "commonmark", policy="fallback")

    assert "\u2610" in output
    assert "- [ ]" not in output

    events = [e for e in report.events if e.rule == "task_list"]
    assert len(events) == 1
    assert events[0].source_syntax == "- [ ] task"


def test_task_list_strict_raises():
    """Strict mode rejects task-list syntax."""
    text = "- [ ] Cannot preserve\n"

    with pytest.raises(UnsupportedConstructError):
        convert(text, "gfm", "commonmark", policy="strict")


def test_commonmark_literal_brackets_are_not_upgraded_to_tasks():
    """CommonMark literal [x] must not become a GFM task on reverse conversion."""
    text = "- [x] literal text\n"
    output, _, _ = convert(text, "commonmark", "gfm")

    assert "- [x]" not in output
    assert "\\[x\\]" in output
    assert "\u2612" not in output



def test_json_cli_report_is_parseable(tmp_path: Path, capsys):
    """The --json flag prints a valid JSON report."""
    input_file = tmp_path / "input.md"
    output_file = tmp_path / "output.md"
    input_file.write_text("- [x] Done\n", encoding="utf-8")

    exit_code = main(
        [
            str(input_file),
            str(output_file),
            "--json",
        ]
    )

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["source_profile"] == "gfm"
    assert any(event["rule"] == "task_list" for event in payload["events"])


def test_commonmark_output_can_be_reparsed():
    """Converted output must be accepted by the CommonMark reader."""
    text = "- [x] Done\n\nThis is ~~struck~~ text.\n"
    output, _, _ = convert(text, "gfm", "commonmark")

    validation_report = ConversionReport(
        "commonmark",
        "commonmark",
        PANDOC_VERSION,
    )
    ast = parse_to_ast(output, "commonmark", validation_report)

    assert ast["blocks"]


def test_checked_marker_can_return_to_gfm_task_syntax():
    """A preserved checked marker can be written back as GFM task syntax."""
    fallback_output, _, _ = convert(
        "- [x] Done\n",
        "gfm",
        "commonmark",
    )

    restored_gfm, _, _ = convert(
        fallback_output,
        "commonmark",
        "gfm",
    )

    assert "- [x]" in restored_gfm
