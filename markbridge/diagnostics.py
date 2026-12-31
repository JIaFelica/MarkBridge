"""Diagnostic events and conversion reports."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass


LEVEL_INFO = "info"
LEVEL_FALLBACK = "fallback"
LEVEL_LOSS = "loss"
LEVEL_WARNING = "warning"


@dataclass
class DiagnosticEvent:
    """One recorded diagnostic event."""

    stage: str
    message: str
    node_type: str | None = None
    policy: str | None = None
    level: str = LEVEL_INFO
    rule: str | None = None
    location: str | None = None
    source_syntax: str | None = None
    target_representation: str | None = None


class ConversionReport:
    """Collect metadata, statistics and diagnostic events."""

    def __init__(
        self,
        source_profile: str,
        target_profile: str,
        pandoc_version: str,
    ):
        self.source_profile = source_profile
        self.target_profile = target_profile
        self.pandoc_version = pandoc_version
        self.events: list[DiagnosticEvent] = []
        self.statistics: dict[str, int] = {}

    def add(
        self,
        stage: str,
        message: str,
        node_type: str | None = None,
        policy: str | None = None,
        level: str = LEVEL_INFO,
        rule: str | None = None,
        location: str | None = None,
        source_syntax: str | None = None,
        target_representation: str | None = None,
    ) -> None:
        """Append a diagnostic event."""
        self.events.append(
            DiagnosticEvent(
                stage=stage,
                message=message,
                node_type=node_type,
                policy=policy,
                level=level,
                rule=rule,
                location=location,
                source_syntax=source_syntax,
                target_representation=target_representation,
            )
        )

    def set_statistic(self, name: str, value: int) -> None:
        """Store a structural statistic."""
        self.statistics[name] = value

    def event_counts(self) -> dict[str, int]:
        """Count events by level."""
        counts: dict[str, int] = {}
        for event in self.events:
            counts[event.level] = counts.get(event.level, 0) + 1
        return counts

    def summary(self) -> dict:
        """Return the machine-readable report dictionary."""
        return {
            "pandoc_version": self.pandoc_version,
            "source_profile": self.source_profile,
            "target_profile": self.target_profile,
            "statistics": self.statistics,
            "event_counts": self.event_counts(),
            "events": [asdict(event) for event in self.events],
        }

    def to_json(self) -> str:
        """Serialise the report as pretty-printed JSON."""
        return json.dumps(self.summary(), indent=2, ensure_ascii=False)

    def to_text(self) -> str:
        """Return a human-readable plain-text report."""
        lines = [
            "MarkBridge conversion report",
            f"  Pandoc version : {self.pandoc_version}",
            f"  Source profile: {self.source_profile}",
            f"  Target profile: {self.target_profile}",
            f"  Statistics     : {self.statistics}",
            f"  Event counts   : {self.event_counts()}",
            "  Events:",
        ]

        for event in self.events:
            prefix = f"    [{event.level}]"
            location = f" @ {event.location}" if event.location else ""
            extra = f" ({event.node_type})" if event.node_type else ""
            lines.append(
                f"{prefix} {event.stage}: {event.message}{location}{extra}"
            )

        return "\n".join(lines)
