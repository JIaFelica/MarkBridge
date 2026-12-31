"""AST adaptation rules for unsupported GFM constructs."""

from __future__ import annotations

from typing import Any

from .diagnostics import ConversionReport, LEVEL_LOSS


STRIKETHROUGH = "Strikeout"

TASK_CHECKED = "\u2612"
TASK_UNCHECKED = "\u2610"

TASK_MARKERS = {
    TASK_CHECKED: ("- [x] task", "literal checked marker"),
    TASK_UNCHECKED: ("- [ ] task", "literal unchecked marker"),
}


class UnsupportedConstructError(Exception):
    """Raised in strict mode when a construct cannot be preserved."""


def adapt_ast(
    ast: dict[str, Any],
    source_profile: str,
    target_profile: str,
    policy: str,
    report: ConversionReport,
) -> None:
    """Apply supported GFM to CommonMark adaptation rules."""
    if source_profile != "gfm" or target_profile != "commonmark":
        return

    _adapt_nodes(ast, "$", policy, report)


def _adapt_nodes(
    node: Any,
    path: str,
    policy: str,
    report: ConversionReport,
) -> Any:
    """Recursively adapt Pandoc AST nodes."""
    if isinstance(node, dict):
        for key, value in list(node.items()):
            node[key] = _adapt_nodes(
                value,
                f"{path}.{key}",
                policy,
                report,
            )
        return node

    if isinstance(node, list):
        result: list[Any] = []

        for index, item in enumerate(node):
            child_path = f"{path}[{index}]"

            if isinstance(item, list):
                _record_task_marker(
                    item,
                    child_path,
                    policy,
                    report,
                )

            if isinstance(item, dict) and item.get("t") == STRIKETHROUGH:
                if policy == "strict":
                    raise UnsupportedConstructError(
                        "Strikethrough at "
                        f"{child_path} cannot be preserved under strict CommonMark."
                    )

                report.add(
                    stage="adapt",
                    message=(
                        "Strikethrough markup removed; "
                        "text kept as plain content."
                    ),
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
                    _adapt_nodes(
                        children,
                        f"{child_path}.c",
                        policy,
                        report,
                    )
                )
            else:
                result.append(
                    _adapt_nodes(item, child_path, policy, report)
                )

        return result

    return node


def _record_task_marker(
    list_item_blocks: list[Any],
    item_path: str,
    policy: str,
    report: ConversionReport,
) -> None:
    """Record a GFM task-list marker found at the start of a list item."""
    if not list_item_blocks:
        return

    first_block = list_item_blocks[0]
    if not isinstance(first_block, dict):
        return

    if first_block.get("t") not in {"Plain", "Para"}:
        return

    inlines = first_block.get("c", [])
    if not inlines or not isinstance(inlines[0], dict):
        return

    marker_node = inlines[0]
    if marker_node.get("t") != "Str":
        return

    marker = marker_node.get("c")
    if marker not in TASK_MARKERS:
        return

    source_syntax, target_representation = TASK_MARKERS[marker]
    location = f"{item_path}[0].c[0]"

    if policy == "strict":
        raise UnsupportedConstructError(
            f"Task-list marker at {location} cannot be preserved "
            "under strict CommonMark."
        )

    report.add(
        stage="adapt",
        message=(
            "Task-list checkbox represented as a literal marker; "
            "interactive task semantics are lost."
        ),
        node_type="TaskMarker",
        policy=policy,
        level=LEVEL_LOSS,
        rule="task_list",
        location=location,
        source_syntax=source_syntax,
        target_representation=target_representation,
    )