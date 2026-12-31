"""Compare direct Pandoc output with MarkBridge policy-aware output."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pypandoc

from markbridge.adapt import UnsupportedConstructError
from markbridge.pipeline import PANDOC_VERSION, convert


CASES = [
    (
        "strikethrough",
        "This is ~~removed~~ text.\n",
    ),
    (
        "checked task",
        "- [x] Done\n",
    ),
    (
        "unchecked task",
        "- [ ] Todo\n",
    ),
    (
        "code block",
        "```\n~~literal~~\n```\n",
    ),
]


def direct_pandoc(text: str) -> str:
    """Convert with Pandoc only, without MarkBridge adaptation rules."""
    return pypandoc.convert_text(
        text,
        to="commonmark",
        format="gfm",
    ).strip()


def markdown_cell(value: str) -> str:
    """Make a compact Markdown table cell."""
    compact = value.replace("\r", "").replace("\n", " \\n ")
    compact = compact.replace("|", "\\|")
    return f"`{compact}`"


def strict_result(text: str) -> str:
    """Show whether strict policy accepts or rejects the input."""
    try:
        convert(text, "gfm", "commonmark", policy="strict")
    except UnsupportedConstructError:
        return "rejected"
    return "accepted"


def main() -> int:
    rows = []

    for name, text in CASES:
        direct_output = direct_pandoc(text)
        fallback_output, _, report = convert(
            text,
            "gfm",
            "commonmark",
            policy="fallback",
        )

        event_names = [
            f"{event.rule}:{event.level}"
            for event in report.events
            if event.rule is not None
        ]
        events = ", ".join(event_names) if event_names else "none"

        output_relation = (
            "same visible output"
            if direct_output == fallback_output.strip()
            else "different output"
        )

        rows.append(
            "| {name} | {direct} | {bridge} | {events} | {strict} | {relation} |".format(
                name=name,
                direct=markdown_cell(direct_output),
                bridge=markdown_cell(fallback_output.strip()),
                events=markdown_cell(events),
                strict=strict_result(text),
                relation=output_relation,
            )
        )

    lines = [
        "# Pandoc baseline comparison",
        "",
        f"Generated with Pandoc {PANDOC_VERSION}.",
        "",
        "Direct Pandoc conversion is compared with MarkBridge fallback conversion. "
        "The `strict` column shows whether MarkBridge rejects the construct.",
        "",
        "| Construct | Direct Pandoc to CommonMark | MarkBridge fallback | MarkBridge events | Strict policy | Output relation |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        "## Interpretation",
        "",
        "MarkBridge does not claim that every converted document must differ from "
        "direct Pandoc output. For task lists, Pandoc may already preserve the "
        "visible Unicode marker. MarkBridge adds explicit policy behaviour, "
        "machine-readable loss events, AST locations and a strict conversion path "
        "that stops instead of producing a lossy file.",
        "",
        "Code-block content is not treated as a GFM construct because its markers "
        "are stored as literal code text rather than semantic AST nodes.",
        "",
    ]

    output_path = ROOT / "docs" / "baseline_comparison.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nBaseline table written to: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())