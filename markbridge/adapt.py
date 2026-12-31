"""AST adaptation rules for unsupported GFM constructs."""

from __future__ import annotations

from typing import Any

from .diagnostics import ConversionReport, LEVEL_LOSS


STRIKETHROUGH = "Strikeout"


class UnsupportedConstructError(Exception):
    """Raised in strict mode when a construct cannot be preserved."""


def adapt_ast(
    ast: dict[str, Any],
    source_profile: str,
    target_profile: str,
    policy: str,
    report: ConversionReport,
) -> None:
    """Apply in-place adaptation rules for the selected direction."""
    if source_profile != "gfm" or target_profile != "commonmark":
        return

    _adapt_strikethrough(ast, "$", policy, report)


def _adapt_strikethrough(node: Any, path: str, policy: str, report: ConversionReport) -> Any:
    if isinstance(node, dict):
        for key, value in list(node.items()):
            node[key] = _adapt_strikethrough(value, f"{path}.{key}", policy, report)
        return node

    if isinstance(node, list):
        result: list[Any] = []
        for index, item in enumerate(node):
            child_path = f"{path}[{index}]"

            if isinstance(item, dict) and item.get("t") == STRIKETHROUGH:
                if policy == "strict":
                    raise UnsupportedConstructError(
                        f"Strikethrough at {child_path} cannot be preserved under strict CommonMark."
                    )

                report.add(
                    stage="adapt",
                    message="Strikethrough markup removed; text kept as plain content.",
                    node_type=STRIKETHROUGH,
                    policy=policy,
                    level=LEVEL_LOSS,
                    rule="strikethrough",
                    location=child_path,
                    source_syntax="~~text~~",
                    target_representation="plain text",
                )

                children = item.get("c", [])
                result.extend(
                    _adapt_strikethrough(children, f"{child_path}.c", policy, report)
                )
            else:
                result.append(_adapt_strikethrough(item, child_path, policy, report))

        return result

    return node