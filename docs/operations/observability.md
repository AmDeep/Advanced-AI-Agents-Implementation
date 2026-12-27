# Workflow observability and telemetry sinks

## Responsibility split

The SQLite event journal is the workflow source of truth. Telemetry exporters are observers and are deliberately fail-open: a collector outage must not turn a completed business workflow into a failed workflow. Sink failures are retained in `WorkflowEngine.telemetry_failures` for the caller to report or alert on.

The event stream contains a workflow ID, monotonically increasing per-workflow sequence, UTC timestamp, event type, payload, previous hash and event hash. The hash chain detects accidental edits and partial writes; it is not a signature and does not prevent an attacker with database write access from rebuilding the chain.

## Available sinks

| Class | Use | Durability |
|---|---|---|
| `MemoryEventSink` | Unit tests and in-process inspection | Process memory only |
| `JsonlEventSink` | Local export and offline replay | Append-only file; host controls rotation/retention |
| `OpenTelemetryLogSink` | Bridge events to an application-configured OpenTelemetry Logs API | Depends on host SDK, processor and exporter |
| Custom `EventSink` | Datadog, Honeycomb, OTLP collector, Kafka or other destination | Defined by host adapter |

## Local example

```python
from pathlib import Path

from agentlab.engine import JsonlEventSink, MemoryEventSink, SQLiteEventJournal, WorkflowEngine

journal = SQLiteEventJournal(Path("reports/run/journal.sqlite3"))
local_trace = JsonlEventSink("reports/run/telemetry.jsonl")
inspection = MemoryEventSink()
engine = WorkflowEngine(journal, telemetry_sinks=(local_trace, inspection))
# Run a WorkflowDefinition with engine.run(...).
# After the run inspect engine.telemetry_failures and journal.verify(run_id).
```

Run the bundled example:

```bash
python examples/telemetry/telemetry_sink_demo.py --output-dir reports/telemetry-demo
```

## OpenTelemetry adapter

Install the optional dependency with `pip install -e '.[observability]'`. Configure the OpenTelemetry LoggerProvider, processor and exporter in the host application (for example an OTLP exporter to an OpenTelemetry Collector), then pass `OpenTelemetryLogSink(logger)` to `WorkflowEngine`. Agent Systems Lab does not silently configure a collector or transmit telemetry to a third party.

OpenTelemetry defines traces, metrics, logs and baggage as complementary signals. This adapter emits structured log records with workflow correlation fields; it does not yet create duration spans or metric instruments. Add an application-owned span processor when span-level timing and distributed trace propagation are required.

## Secret and privacy rules

- `SQLiteEventJournal.append` redacts common API-key and bearer-token patterns before serializing event payloads.
- Workflow step outputs containing a detected credential-like value are rejected rather than stored in the idempotency result table. Persist a secret-manager reference, never the secret itself.
- Redaction is pattern-based and cannot identify every secret or personal data type. Do not place PII or credentials in step inputs, outputs, error text or event metadata.
- JSONL sink file permissions, rotation, retention, encryption and access controls are responsibilities of the host deployment.
- Telemetry sink failures never block the primary journal, but `telemetry_failures` must be monitored. A missing external export must not be mistaken for a missing durable journal event.

## Operational checks

1. Verify the local hash chain with `journal.verify(workflow_id)`.
2. Check sequence continuity and timestamps in JSONL exports.
3. Alert on a non-empty `telemetry_failures` collection.
4. Test exporter outage, file permission failure and disk-full handling before production rollout.
5. Define retention and deletion rules for event payloads separately from application state retention.

## Production boundary

This is a local modular-monolith adapter, not a managed observability platform. For a distributed deployment, export trace context across worker boundaries, use a shared collector, redact fields using an allowlist schema, configure PII processors and retention, and monitor exporter backpressure. See the [OpenTelemetry signals documentation](https://opentelemetry.io/docs/concepts/signals/) and [instrumentation guide](https://opentelemetry.io/docs/concepts/instrumentation/).
