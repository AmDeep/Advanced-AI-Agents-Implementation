"""Bounded DAG workflow executor with retry, idempotency replay and compensation."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import math
import time
import uuid
from typing import Any, Mapping

from .contracts import StepContext, WorkflowDefinition, WorkflowRunResult, canonical_json
from .journal import EventRecord, SQLiteEventJournal
from .telemetry import EventSink, SinkFailure
from ..observability import json_safe


class WorkflowValidationError(ValueError):
    """Raised when a workflow graph is invalid or cannot make progress."""


class WorkflowEngine:
    def __init__(self, journal: SQLiteEventJournal, *, sleep=time.sleep,
                 telemetry_sinks: tuple[EventSink, ...] | list[EventSink] = ()) -> None:
        self.journal = journal
        self._sleep = sleep
        self.telemetry_sinks = tuple(telemetry_sinks)
        self.telemetry_failures: list[SinkFailure] = []

    def _record(self, workflow_id: str, event_type: str, payload: dict[str, Any]) -> EventRecord:
        event = self.journal.append(workflow_id, event_type, payload)
        # Fan-out is deliberately fail-open. The durable workflow journal is the
        # system of record; exporter outages are surfaced separately to operators.
        for sink in self.telemetry_sinks:
            try:
                sink_result = sink.publish(event)
                if isinstance(sink_result, (list, tuple)) and all(
                    isinstance(item, SinkFailure) for item in sink_result
                ):
                    self.telemetry_failures.extend(sink_result)
            except Exception as exc:
                self.telemetry_failures.append(SinkFailure(
                    type(sink).__name__, workflow_id, event.sequence,
                    f"{type(exc).__name__}: {exc}",
                ))
        return event

    @staticmethod
    def validate_graph(definition: WorkflowDefinition) -> tuple[str, ...]:
        steps = {step.name: step for step in definition.steps}
        indegree = {name: len(step.depends_on) for name, step in steps.items()}
        dependents: dict[str, list[str]] = {name: [] for name in steps}
        for step in definition.steps:
            for dependency in step.depends_on:
                dependents[dependency].append(step.name)
        ready = sorted(name for name, degree in indegree.items() if degree == 0)
        order: list[str] = []
        while ready:
            name = ready.pop(0)
            order.append(name)
            for child in sorted(dependents[name]):
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
                    ready.sort()
        if len(order) != len(steps):
            cycle_members = sorted(name for name, degree in indegree.items() if degree > 0)
            raise WorkflowValidationError(f"workflow contains a dependency cycle: {cycle_members}")
        return tuple(order)

    def run(
        self,
        definition: WorkflowDefinition,
        inputs: Mapping[str, Any],
        *,
        workflow_id: str | None = None,
        timeout_seconds: float = 120.0,
        resume: bool = True,
    ) -> WorkflowRunResult:
        if not isinstance(inputs, Mapping):
            raise TypeError("workflow inputs must be a mapping")
        if (isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float))
                or not math.isfinite(timeout_seconds) or timeout_seconds <= 0):
            raise ValueError("timeout_seconds must be a finite positive number")
        input_data = dict(inputs)
        # Validate JSON serializability before writing any events.
        canonical_json(input_data)
        order = self.validate_graph(definition)
        run_id = workflow_id or str(uuid.uuid4())
        start = time.perf_counter()
        deadline = time.time() + timeout_seconds
        by_name = {step.name: step for step in definition.steps}
        outputs: dict[str, dict[str, Any]] = {}
        errors: dict[str, str] = {}
        completed_order: list[str] = []
        compensated: list[str] = []
        pending = set(by_name)
        statuses: dict[str, str] = {name: "pending" for name in by_name}
        input_sha256 = hashlib.sha256(canonical_json(input_data).encode("utf-8")).hexdigest()
        prior_events = self.journal.events(run_id)
        previously_compensated = {
            event.payload.get("step") for event in prior_events
            if event.event_type == "step_compensated"
        }
        if prior_events:
            if not resume:
                raise ValueError("workflow_id already has history; resume must be enabled")
            prior_start = next((event for event in prior_events if event.event_type == "workflow_started"), None)
            if prior_start is None:
                raise ValueError("existing workflow history has no workflow_started event")
            if not self.journal.verify(run_id)["valid"]:
                raise ValueError("existing workflow journal failed hash-chain verification")
            prior_payload = prior_start.payload
            if (prior_payload.get("name") != definition.name
                    or prior_payload.get("version") != definition.version
                    or prior_payload.get("input_sha256") != input_sha256
                    or prior_payload.get("step_order") != list(order)):
                raise ValueError("workflow_id is already bound to a different workflow contract or input")
        self._record(run_id, "workflow_started", {
            "name": definition.name, "version": definition.version,
            "input_sha256": input_sha256,
            "step_order": list(order), "resume": resume,
        })

        def execute_step(name: str) -> tuple[str, dict[str, Any], bool]:
            step = by_name[name]
            idem_material = {"workflow_id": run_id, "workflow": definition.name, "version": definition.version,
                             "step": name, "input": input_data,
                             "dependencies": {dep: outputs[dep] for dep in step.depends_on}}
            idem_key = hashlib.sha256(canonical_json(idem_material).encode("utf-8")).hexdigest()
            if resume and step.idempotent:
                cached = self.journal.get_step_result(idem_key)
                if cached is not None:
                    self._record(run_id, "step_replayed", {"step": name, "idempotency_key": idem_key})
                    return name, cached, True
            attempts = step.retry.max_attempts
            last_error = "unknown step failure"
            for attempt in range(1, attempts + 1):
                if time.time() > deadline:
                    raise TimeoutError("workflow execution deadline exceeded")
                context = StepContext(
                    workflow_id=run_id, workflow_name=definition.name, step_name=name,
                    attempt=attempt, input=json.loads(canonical_json(input_data)),
                    outputs=json.loads(canonical_json(outputs)),
                    idempotency_key=idem_key, deadline_epoch=deadline,
                    run_directory=self.journal.path.parent.resolve(),
                )
                self._record(run_id, "step_started", {
                    "step": name, "attempt": attempt, "idempotency_key": idem_key,
                    "dependencies": list(step.depends_on),
                })
                try:
                    raw = step.handler(context)
                    if not isinstance(raw, Mapping):
                        raise TypeError(f"step {name} must return a mapping")
                    value = json.loads(canonical_json(dict(raw)))
                    # Do not persist bearer/API credentials in event history or replay stores.
                    if canonical_json(json_safe(value)) != canonical_json(value):
                        raise ValueError("step output contains a credential-like secret; persist a secret reference instead")
                    if step.idempotent:
                        self.journal.save_step_result(idem_key, run_id, name, value)
                    return name, value, False
                except Exception as exc:
                    last_error = f"{type(exc).__name__}: {exc}"
                    retryable = isinstance(exc, step.retry.retry_exceptions)
                    self._record(run_id, "step_attempt_failed", {
                        "step": name, "attempt": attempt, "error": last_error,
                        "retryable": retryable,
                    })
                    if not retryable or attempt >= attempts:
                        break
                    delay = step.retry.delay_for(attempt)
                    if delay:
                        self._sleep(delay)
            raise RuntimeError(last_error)

        failure = False
        while pending and not failure:
            ready = sorted(
                name for name in pending
                if all(statuses[dependency] == "succeeded" for dependency in by_name[name].depends_on)
            )
            if not ready:
                blocked = sorted(pending)
                errors["workflow"] = f"no runnable steps remain; blocked steps: {blocked}"
                failure = True
                break
            wave = ready[:definition.max_parallel_steps]
            with ThreadPoolExecutor(max_workers=min(definition.max_parallel_steps, len(wave))) as pool:
                futures = {pool.submit(execute_step, name): name for name in wave}
                wave_results: dict[str, tuple[dict[str, Any], bool]] = {}
                for future in as_completed(futures):
                    name = futures[future]
                    try:
                        _, value, replayed = future.result()
                        wave_results[name] = (value, replayed)
                    except Exception as exc:
                        errors[name] = f"{type(exc).__name__}: {exc}"
                        statuses[name] = "failed"
                        self._record(run_id, "step_failed", {"step": name, "error": errors[name]})
                        failure = True
                for name in sorted(wave_results):
                    value, replayed = wave_results[name]
                    outputs[name] = value
                    statuses[name] = "succeeded"
                    pending.discard(name)
                    completed_order.append(name)
                    if not replayed:
                        self._record(run_id, "step_succeeded", {"step": name, "output": value})
                for name in wave:
                    pending.discard(name)
            if time.time() > deadline and pending:
                errors["workflow"] = "workflow execution deadline exceeded"
                failure = True

        if failure and definition.compensation_on_failure:
            for name in reversed(completed_order):
                step = by_name[name]
                if step.compensator is None:
                    continue
                try:
                    if name in previously_compensated:
                        continue
                    context = StepContext(
                        workflow_id=run_id, workflow_name=definition.name, step_name=name,
                        attempt=1, input=json.loads(canonical_json(input_data)),
                        outputs=json.loads(canonical_json(outputs)),
                        idempotency_key=f"compensate:{run_id}:{name}", deadline_epoch=deadline,
                        run_directory=self.journal.path.parent.resolve(),
                    )
                    result = step.compensator(context, json.loads(canonical_json(outputs[name]))) or {}
                    result = json.loads(canonical_json(dict(result)))
                    compensated.append(name)
                    self._record(run_id, "step_compensated", {"step": name, "result": dict(result)})
                except Exception as exc:
                    errors[f"compensation:{name}"] = f"{type(exc).__name__}: {exc}"
                    self._record(run_id, "compensation_failed", {"step": name, "error": errors[f"compensation:{name}"]})

        status = "failed" if failure else "completed"
        verification = self.journal.verify(run_id)
        if not verification["valid"]:
            status = "failed"
            errors["journal"] = "; ".join(verification["issues"])
        duration_ms = round((time.perf_counter() - start) * 1000, 3)
        self._record(run_id, "workflow_finished", {
            "status": status, "completed_steps": completed_order,
            "compensated_steps": compensated, "errors": errors, "duration_ms": duration_ms,
        })
        final_events = self.journal.events(run_id)
        return WorkflowRunResult(
            run_id, definition.name, status, outputs, errors,
            tuple(completed_order), tuple(compensated), len(final_events), duration_ms,
        )
