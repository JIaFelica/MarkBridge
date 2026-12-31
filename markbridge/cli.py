"""Command-line interface for MarkBridge."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__:
    from .adapt import UnsupportedConstructError
    from .pipeline import convert
    from .profiles import supported_profiles
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from markbridge.adapt import UnsupportedConstructError
    from markbridge.pipeline import convert
    from markbridge.profiles import supported_profiles


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="markbridge",
        description=(
            "Convert Markdown between CommonMark and GFM "
            "through a Pandoc AST."
        ),
    )

    parser.add_argument("input", help="Path to the source Markdown file.")
    parser.add_argument("output", help="Path where converted Markdown is written.")

    parser.add_argument(
        "--from",
        dest="source",
        default="gfm",
        choices=supported_profiles(),
        help="Source Markdown profile (default: gfm).",
    )

    parser.add_argument(
        "--to",
        dest="target",
        default="commonmark",
        choices=supported_profiles(),
        help="Target Markdown profile (default: commonmark).",
    )

    parser.add_argument(
        "--policy",
        default="fallback",
        choices=["fallback", "strict"],
        help="Policy for unsupported GFM constructs.",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the report as JSON instead of human-readable text.",
    )

    return parser


def run(args: argparse.Namespace) -> int:
    """Read input, convert it, write output and print the report."""
    source_path = Path(args.input)
    if not source_path.exists():
        print(f"Error: input file not found: {source_path}", file=sys.stderr)
        return 1

    markdown_text = source_path.read_text(encoding="utf-8")

    try:
        output, _ast, report = convert(
            markdown_text,
            source_profile=args.source,
            target_profile=args.target,
            policy=args.policy,
        )
    except UnsupportedConstructError as exc:
        print(f"Strict policy rejected the input: {exc}", file=sys.stderr)
        return 3

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")

    if args.json:
        print(report.to_json())
    else:
        print(report.to_text())
        print(f"\nConverted Markdown written to: {output_path}")

    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
