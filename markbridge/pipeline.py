"""Core MarkBridge conversion pipeline."""

from __future__ import annotations

import json
from typing import Any

import pypandoc

from .adapt import adapt_ast
from .diagnostics import LEVEL_INFO, ConversionReport
from .profiles import get_profile


PANDOC_VERSION = pypandoc.get_pandoc_version()


def parse_to_ast(
    markdown_text: str,
    source_profile: str,
    report: ConversionReport,
) -> dict[str, Any]:
    """Parse Markdown into a Pandoc JSON AST."""
    profile = get_profile(source_profile)

    report.add(
        stage="parsing",
        message=f"Parsing input with reader '{profile.reader}'.",
        level=LEVEL_INFO,
    )

    ast_json = pypandoc.convert_text(
        markdown_text,
        to="json",
        format=profile.reader,
    )
    ast: dict[str, Any] = json.loads(ast_json)

    block_count = len(ast.get("blocks", []))
    report.set_statistic("source_block_count", block_count)
    report.add(
        stage="parsing",
        message=f"AST contains {block_count} top-level block(s).",
        level=LEVEL_INFO,
    )
    return ast


def ast_to_markdown(
    ast: dict[str, Any],
    target_profile: str,
    report: ConversionReport,
) -> str:
    """Serialise an AST into target-profile Markdown."""
    profile = get_profile(target_profile)

    report.add(
        stage="writing",
        message=f"Serialising AST with writer '{profile.writer}'.",
        level=LEVEL_INFO,
    )

    ast_json = json.dumps(ast, ensure_ascii=False)
    output = pypandoc.convert_text(
        ast_json,
        to=profile.writer,
        format="json",
    )
    report.set_statistic("target_block_count", len(ast.get("blocks", [])))
    return output


def convert(
    markdown_text: str,
    source_profile: str,
    target_profile: str,
    policy: str = "fallback",
) -> tuple[str, dict[str, Any], ConversionReport]:
    """Parse, adapt and write Markdown."""
    source = get_profile(source_profile)
    target = get_profile(target_profile)

    if policy not in {"fallback", "strict"}:
        raise ValueError(f"Unsupported policy: {policy}")

    report = ConversionReport(
        source_profile=source.key,
        target_profile=target.key,
        pandoc_version=PANDOC_VERSION,
    )

    report.add(
        stage="configuration",
        message=(
            f"Source='{source.key}', target='{target.key}', "
            f"policy='{policy}'."
        ),
        level=LEVEL_INFO,
    )

    ast = parse_to_ast(markdown_text, source.key, report)
    adapt_ast(ast, source.key, target.key, policy, report)
    output = ast_to_markdown(ast, target.key, report)

    report.add(
        stage="complete",
        message="Conversion finished.",
        level=LEVEL_INFO,
    )
    return output, ast, report
