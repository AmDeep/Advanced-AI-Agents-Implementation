"""Typed contracts for workflow graphs and execution contexts."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import math
import re
from typing import Any, Callable, Mapping

JsonObject = dict[str, Any]
StepHandler = Callable[["StepContext"], Mapping[str, Any]]
Compensator = Callable[["StepContext", Mapping[str, Any]], Mapping[str, Any] | None]


def canonical_json(value: Any) -> str:
    """Stable JSON serialization; rejects NaN and unsupported Python objects."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def content_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 1
    base_delay_seconds: float = 0.0
    multiplier: float = 2.0
    max_delay_seconds: float = 5.0
    retry_exceptions: tuple[type[Exception], ...] = (Exception,)

    def __post_init__(self) -> None:
        if isinstance(self.max_attempts, bool) or not isinstance(self.max_attempts, int) or self.max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        for name, value in (("base_delay_seconds", self.base_delay_seconds),
                            ("multiplier", self.multiplier), ("max_delay_seconds", self.max_delay_seconds)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        if self.multiplier < 1:
            raise ValueError("multiplier must be >= 1")
        if not isinstance(self.retry_exceptions, tuple) or not self.retry_exceptions or any(
            not isinstance(item, type) or not issubclass(item, Exception) for item in self.retry_exceptions
        ):
            raise TypeError("retry_exceptions must be a non-empty tuple of Exception classes")

    def delay_for(self, failed_attempt: int) -> float:
        if failed_attempt < 1:
            raise ValueError("failed_attempt must be >= 1")
        return min(self.max_delay_seconds, self.base_delay_seconds * self.multiplier ** (failed_attempt - 1))


@dataclass(frozen=True)
class StepDefinition:
    name: str
    handler: StepHandler
    depends_on: tuple[str, ...] = ()
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    compensator: Compensator | None = None
    description: str = ""
    idempotent: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", self.name):
            raise ValueError("step name must match [A-Za-z][A-Za-z0-9_-]{0,63}")
        if not callable(self.handler):
            raise TypeError("step handler must be callable")
        if not isinstance(self.depends_on, tuple) or any(not isinstance(item, str) or not item for item in self.depends_on):
            raise ValueError("depends_on must be a tuple of step names")
        if len(self.depends_on) != len(set(self.depends_on)):
            raise ValueError("dependencies must be unique")
        if self.name in self.depends_on:
            raise ValueError("step cannot depend on itself")
        if not isinstance(self.retry, RetryPolicy):
            raise TypeError("retry must be a RetryPolicy")
        if self.compensator is not None and not callable(self.compensator):
            raise TypeError("compensator must be callable")
        if not isinstance(self.idempotent, bool):
            raise TypeError("idempotent must be boolean")


@dataclass(frozen=True)
class WorkflowDefinition:
    name: str
    version: str
    steps: tuple[StepDefinition, ...]
    max_parallel_steps: int = 4
    max_total_steps: int = 100
    compensation_on_failure: bool = True

    def __post_init__(self) -> None:
        if (not isinstance(self.name, str) or not self.name.strip()
                or not isinstance(self.version, str) or not self.version.strip()):
            raise ValueError("workflow name and version must be non-empty strings")
        if not isinstance(self.steps, tuple) or not self.steps or any(
            not isinstance(step, StepDefinition) for step in self.steps
        ):
            raise ValueError("workflow must contain a tuple of StepDefinition values")
        if isinstance(self.max_parallel_steps, bool) or not isinstance(self.max_parallel_steps, int) or self.max_parallel_steps < 1:
            raise ValueError("max_parallel_steps must be a positive integer")
        if isinstance(self.max_total_steps, bool) or not isinstance(self.max_total_steps, int) or self.max_total_steps < 1:
            raise ValueError("max_total_steps must be a positive integer")
        if len(self.steps) > self.max_total_steps:
            raise ValueError("workflow exceeds max_total_steps")
        names = [step.name for step in self.steps]
        if len(names) != len(set(names)):
            raise ValueError("workflow step names must be unique")
        unknown = {dep for step in self.steps for dep in step.depends_on} - set(names)
        if unknown:
            raise ValueError(f"unknown dependencies: {sorted(unknown)}")
        if not isinstance(self.compensation_on_failure, bool):
            raise TypeError("compensation_on_failure must be boolean")


@dataclass(frozen=True)
class StepContext:
    workflow_id: str
    workflow_name: str
    step_name: str
    attempt: int
    input: Mapping[str, Any]
    outputs: Mapping[str, Mapping[str, Any]]
    idempotency_key: str
    deadline_epoch: float | None = None
    run_directory: Path | None = None

    def output(self, step_name: str) -> Mapping[str, Any]:
        try:
            return self.outputs[step_name]
        except KeyError as exc:
            raise KeyError(f"step output not available: {step_name}") from exc

    def check_deadline(self) -> None:
        """Cooperative deadline check; handlers must call this around long work."""
        if self.deadline_epoch is not None and datetime.now(timezone.utc).timestamp() > self.deadline_epoch:
            raise TimeoutError("workflow execution deadline exceeded")


@dataclass(frozen=True)
class WorkflowRunResult:
    workflow_id: str
    workflow_name: str
    status: str
    outputs: Mapping[str, Mapping[str, Any]]
    errors: Mapping[str, str]
    completed_steps: tuple[str, ...]
    compensated_steps: tuple[str, ...]
    event_count: int
    duration_ms: float

    def to_dict(self) -> JsonObject:
        return {
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "status": self.status,
            "outputs": {key: dict(value) for key, value in self.outputs.items()},
            "errors": dict(self.errors),
            "completed_steps": list(self.completed_steps),
            "compensated_steps": list(self.compensated_steps),
            "event_count": self.event_count,
            "duration_ms": self.duration_ms,
        }
