# Agent Systems Lab: reference architecture v0.8

This document describes the executable architecture introduced in v0.8. It is a modular monolith for local reproducibility, with boundaries that can be moved behind services when a deployment needs independent scaling. It is not presented as a production distributed control plane.

## System context

```mermaid
flowchart TB
  User[Engineer / operator] --> CLI[CLI]
  User --> API[Optional FastAPI control plane]
  CLI --> Projects[19 topic project workflows]
  API --> Projects
  CLI --> Apps[Vertical applications]
  Projects --> Engine[Workflow engine]
  Apps --> Engine
  Engine --> Registry[Agent capability registry]
  Engine --> Broker[Policy-aware tool broker]
  Engine --> Providers[Provider adapters and routing]
  Engine --> Journal[(SQLite event journal)]
  Engine --> Artifacts[Artifact and evidence bundles]
  Apps --> AppDB[(Application SQLite state)]
  Providers --> External[Optional model APIs]
```

## Package boundaries

| Package | Responsibility | Main contracts |
|---|---|---|
| `agentlab.engine` | DAG execution, retries, idempotency, compensation, event journal | `WorkflowDefinition`, `StepDefinition`, `StepContext`, `WorkflowEngine` |
| `agentlab.topic_projects` | One independent executable workflow per requested topic | `build() -> WorkflowDefinition`, topic runner; journal-scoped runtime workspace keeps output references portable |
| `agentlab.use_cases` | Complete business applications that compose the shared engine and safety primitives | support desk, incident operations, and evaluation/release-gating applications |
| `agentlab.evaluation_workbench` | Modular evaluation data contracts, policies, deterministic graders, and reusable evaluation application | `EvaluationCase`, `EvaluationPolicy`, `EvidenceRubric`, `EvaluationWorkbench` |
| `agentlab.control_plane` | Optional authenticated local API for listing/launching/inspecting runs | FastAPI application factory, run index |
| `agentlab.runtime` / `providers` | Provider-neutral model contracts, token budgets, circuit-breaker wrappers | provider interfaces and result contracts |
| `agentlab.memory`, `a2a`, `reliability` | Memory tiers, message/task lifecycle, checkpoint and retry primitives | typed stores, envelopes, recovery contracts |
| `agentlab.evaluation`, `grading`, `trajectory_audit` | Dataset evaluation, grader calibration, trajectory policy checks | scorecards, audits and labelled fixtures |
| `agentlab.sandbox`, `cua`, `tools` | Constrained execution examples and tool safety | action schemas, policy checks, subprocess boundary |
| `agentlab.observability` | JSON-safe events, artifact manifests, stable serialization | trace records, manifest helpers |
| `agentlab.engine.telemetry` | Vendor-neutral workflow event fan-out and exporter failure isolation | `EventSink`, `JsonlEventSink`, `OpenTelemetryLogSink` |

## Workflow lifecycle

```mermaid
stateDiagram-v2
  [*] --> Validating
  Validating --> Rejected: invalid graph / schema
  Validating --> Running: contract accepted
  Running --> Retrying: retryable failure
  Retrying --> Running: attempts remain
  Running --> Compensating: terminal failure + compensation enabled
  Compensating --> Failed
  Running --> Verifying: all steps complete
  Verifying --> Completed: acceptance + journal valid
  Verifying --> Failed: journal / acceptance failure
  Completed --> [*]
  Failed --> [*]
  Rejected --> [*]
```

1. Validate names, dependencies, bounds, JSON-safe input and acyclic graph.
2. Append a workflow-start event and derive run-scoped idempotency keys.
3. Select ready DAG nodes and execute up to `max_parallel_steps` workers.
4. Retry only configured exception types with bounded exponential backoff.
5. Persist successful idempotent outputs and emit step lifecycle events.
6. On terminal failure, invoke available compensators in reverse completion order.
7. Verify the event hash chain, produce a result, and package outputs and checksums.

The execution context also exposes the journal-scoped run directory as runtime metadata. Topic projects use safe workspace helpers to avoid putting machine-specific absolute paths into workflow inputs, event payloads, or generated evidence. Workspace references are relative and checked to remain inside the run workspace.

`StepContext.check_deadline()` is cooperative. Python threads cannot safely preempt arbitrary running handlers. A handler that ignores its context can outlive the engine's intended deadline. Use a dedicated worker process or a durable workflow platform for untrusted or hard-bounded work.

## Delivery and consistency semantics

- The local journal is append-only through its public API and detects accidental/tamper edits through a per-run hash chain. An attacker with direct database write access can rewrite both events and hashes; export/sign chain heads to an external append-only store for stronger integrity.
- Idempotency is scoped to a workflow run. It prevents a retry/resume from re-running a successfully persisted step in the same run; it is not a universal exactly-once guarantee for external effects.
- External operations need an idempotency key accepted by the target service, or a reconciliation step before retry.
- Compensation is a best-effort saga action, not rollback of arbitrary external state.
- The broker's one-time approval consumption is process-local. Multi-replica deployments need atomic, shared consumption storage.

## Trust boundaries

Model outputs, browser page contents, files, retrieved knowledge and tool results are untrusted data. Only application policy may authorize tools. The execution environment—not prompts—must restrict filesystem, process, network and credential access. Consequential actions require a separately issued action-bound grant and post-action verification.

## Extension points

- Add a `ModelProvider` implementation in `runtime.py` or `engine/providers.py`.
- Add tools via `ToolDefinition` and a narrow `ActionPolicy` allowlist.
- Add a topic project by implementing `build()` in `topic_projects/` and registering its slug in `runner.PROJECTS`.
- Add a vertical application under `use_cases/`, with a versioned input schema, state store, audit event, outputs, tests and runbook.
- Move event storage from SQLite to PostgreSQL, or execution to Temporal / another durable orchestrator, behind interfaces rather than changing business logic.

## Architecture decisions

See [ADRs](adr/0001-offline-first.md) for offline-first fixtures, [A2A delivery semantics](adr/0002-a2a-at-least-once.md), [memory promotion](adr/0003-reviewed-memory-promotion.md), [mock CUA boundaries](adr/0004-mock-cua-boundary.md), and this architecture's [production gap matrix](operations/production-readiness-matrix.md).

## Telemetry fan-out and secret policy

`WorkflowEngine` publishes journal records to configured `EventSink` implementations after the SQLite append. Available sinks are `MemoryEventSink`, `JsonlEventSink`, `CompositeEventSink` and the optional `OpenTelemetryLogSink`. The journal is authoritative; secondary telemetry is fail-open and sink errors are exposed through `telemetry_failures`. Common API-key/bearer patterns are redacted from journal payloads, and step outputs containing credential-like values are rejected before idempotency persistence. Redaction is not a substitute for data minimization; applications must keep PII out of workflow event payloads. See the [observability guide](operations/observability.md).
