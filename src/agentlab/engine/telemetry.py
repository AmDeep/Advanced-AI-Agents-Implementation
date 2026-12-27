"""Vendor-neutral telemetry sinks for workflow event streams.

The workflow journal remains the source of truth. Telemetry sinks are secondary
observers: a telemetry outage must never change a business workflow outcome.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from threading import RLock
from typing import Any, Protocol

from ..observability import json_safe
from .journal import EventRecord


class EventSink(Protocol):
    """Observer contract implemented by JSONL, OpenTelemetry, or custom sinks."""

    def publish(self, event: EventRecord) -> Any: ...


@dataclass(frozen=True)
class SinkFailure:
    sink: str
    workflow_id: str
    sequence: int
    error: str


class MemoryEventSink:
    """Thread-safe event collector intended for tests and local inspection."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.records: list[dict[str, Any]] = []

    def publish(self, event: EventRecord) -> None:
        with self._lock:
            self.records.append(json_safe(event.to_dict()))


class JsonlEventSink:
    """Append-only structured telemetry sink with flush-on-record semantics."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()

    def publish(self, event: EventRecord) -> None:
        rendered = json.dumps(json_safe(event.to_dict()), sort_keys=True, allow_nan=False) + "\n"
        with self._lock:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(rendered)
                handle.flush()


class CompositeEventSink:
    """Fan out to multiple sinks; individual failures are returned to the caller."""

    def __init__(self, sinks: list[EventSink] | tuple[EventSink, ...]) -> None:
        self.sinks = tuple(sinks)

    def publish(self, event: EventRecord) -> list[SinkFailure]:
        failures: list[SinkFailure] = []
        for sink in self.sinks:
            try:
                sink.publish(event)
            except Exception as exc:  # Telemetry must not take down the workflow.
                failures.append(SinkFailure(
                    type(sink).__name__, event.workflow_id, event.sequence,
                    f"{type(exc).__name__}: {exc}",
                ))
        return failures


class OpenTelemetryLogSink:
    """Optional bridge to the OpenTelemetry Logs API.

    Pass an SDK/API logger implementing ``emit`` or install OpenTelemetry and let
    this class resolve the global logger. The collector/exporter is configured by
    the application, not implicitly by Agent Systems Lab.
    """

    def __init__(self, logger: Any | None = None, *, instrumentation_scope: str = "agentlab") -> None:
        if logger is None:
            try:
                from opentelemetry._logs import get_logger  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError("install the observability extra to use OpenTelemetryLogSink") from exc
            logger = get_logger(instrumentation_scope)
        if not callable(getattr(logger, "emit", None)):
            raise TypeError("OpenTelemetry logger must expose emit(record=...)")
        self.logger = logger

    def publish(self, event: EventRecord) -> None:
        # Use the stable Logs API's generic keyword contract. SDK-specific resource,
        # processor and exporter setup deliberately belongs to the host application.
        self.logger.emit(
            body=f"agentlab.{event.event_type}",
            attributes={
                "agentlab.workflow_id": event.workflow_id,
                "agentlab.sequence": event.sequence,
                "agentlab.event_type": event.event_type,
                "agentlab.event_hash": event.event_hash,
                "agentlab.payload": json.dumps(json_safe(event.payload), sort_keys=True),
            },
        )
