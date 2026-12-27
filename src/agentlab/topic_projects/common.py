"""Shared helpers for topic-specific project workflows."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ..engine import RetryPolicy, StepDefinition, WorkflowDefinition


def work_dir(context) -> Path:
    """Return this run's private workspace, derived from the journal location.

    Workspace locations are runtime metadata, not serialized input. This keeps
    reference results portable when the repository is extracted elsewhere.
    """
    if context.run_directory is None:
        raise RuntimeError("workflow engine did not provide a run directory")
    path = (Path(context.run_directory) / "workspace").resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def workspace_reference(context, path: str | Path) -> str:
    """Return a safe workspace-relative path for JSON/event artifacts."""
    base = work_dir(context)
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(base).as_posix()
    except ValueError as exc:
        raise ValueError("workspace artifact path escapes the run workspace") from exc


def workspace_file(context, reference: str | Path) -> Path:
    """Resolve an artifact reference and reject traversal outside the workspace."""
    base = work_dir(context)
    candidate = (base / reference).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise ValueError("workspace artifact reference escapes the run workspace") from exc
    return candidate


def write_json(path: Path, payload: Any) -> str:
    import json
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    return str(path)


def step(name: str, handler: Callable, *, depends_on: tuple[str, ...] = (),
         description: str = "", retries: int = 1, compensator=None, idempotent: bool = True) -> StepDefinition:
    return StepDefinition(
        name=name, handler=handler, depends_on=depends_on,
        retry=RetryPolicy(max_attempts=retries, base_delay_seconds=0.005, max_delay_seconds=0.02),
        compensator=compensator, description=description, idempotent=idempotent,
    )


def workflow(name: str, *steps: StepDefinition, parallel: int = 4) -> WorkflowDefinition:
    return WorkflowDefinition(name=name, version="1.0.0", steps=tuple(steps), max_parallel_steps=parallel)


def verified(payload: dict[str, Any], key: str = "passed") -> dict[str, Any]:
    if payload.get(key) is not True:
        raise AssertionError(f"acceptance verification failed: {payload}")
    return payload
