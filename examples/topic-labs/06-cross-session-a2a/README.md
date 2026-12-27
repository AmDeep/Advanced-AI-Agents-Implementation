# T06. Cross-session coordination and A2A

## Why this pattern exists

Route a durable message between agents, preserve message identity and session context, deliver at least once through leases, and make duplicate/retry/dead-letter behavior explicit.

## End-to-end workflow

1. Register a local capability descriptor and discover a specialist that declares the required capability.
2. Create a task using a task ID, a separate context ID, a structured input message and metadata.
3. Advance the task through `submitted` and `working` using guarded state transitions and revision checks.
4. Attach a typed result artifact while the task is working; reject conflicting reuse of an artifact ID.
5. Complete the task, reopen SQLite, and confirm status history, context correlation and artifact recovery.
6. Separately enqueue a delivery envelope with a stable message ID, lease it to a worker, and reject duplicate identity reuse.
7. Acknowledge only after handling; retry or dead-letter failures according to the delivery policy.

```mermaid
flowchart TD
  A[Capability request] --> D[Register and discover specialist]
  D --> T[Create taskId + contextId]
  T --> W[submitted -> working]
  W --> X[Attach typed artifact]
  X --> C[Complete task and freeze artifacts]
  C --> R[Reopen store and verify history]
  R --> Q[Enqueue separate delivery message]
  Q --> L[Lease, process, acknowledge]
  L --> V[Verify retries, dedupe and DLQ contract]
  V --> O[Write trace and manifest]
```

## Code map

- `src/agentlab/a2a.py` — local capability discovery and task/context/artifact persistence.
- `src/agentlab/memory.py` and `src/agentlab/orchestration.py` — separate leased delivery queue.

## Regression tests

- `tests/test_a2a_lifecycle.py` — discovery, task transitions, revision conflicts, artifact rules, persistence and invalid transitions.
- `tests/test_memory_reliability.py` — lease ownership, retry, expired lease, dead-letter and message identity.
- `tests/test_memory_orchestration.py` — local agent dispatch and durable message basics.

## Inputs and outputs

The deterministic reference demo constructs its own small fixture so the lab runs offline with no credentials. The exact scenario and acceptance criteria are stored in `scenario.json`. Each execution writes:

- `scenario.json` — immutable copy of the scenario used.
- `workflow.json` — ordered flow, code/test anchors, failure modes and evidence boundary.
- `run.json` and `result.json` — run identity and full demo result.
- `acceptance.json` — expected/actual values for every acceptance criterion.
- `events.jsonl` — ordered lifecycle events; not a provider/model trace.
- `metrics.json` — runtime and acceptance metrics.
- `artifact_manifest.json` — SHA-256 checksums for all other artifacts.

## Acceptance contract

| Result path | Operator | Expected value |
|---|---|---|
| `first_send_accepted` | `true` | `""` |
| `duplicate_rejected` | `true` | `""` |
| `received_count` | `eq` | `1` |

## Failure modes

- A local queue is not A2A 1.0 protocol conformance.
- At-least-once delivery can duplicate side effects.
- Retries without deduplication corrupt downstream systems.

## Controls and operating guidance

- Implement Agent Cards, task states, Parts/Artifacts, streaming and auth when claiming A2A interoperability.
- Use transactional outbox/inbox or downstream idempotency.
- Separate contextId from taskId and tenant identity.

## Primary references

- https://a2a-protocol.org/v1.0.0/specification
- https://github.com/a2aproject/A2A
- https://modelcontextprotocol.io/specification/2026-07-28/basic

## Run

From the repository root:

```bash
python -m agentlab topic-lab cross-session-a2a --output-dir reports/topic-labs/cross-session-a2a
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The SQLite bus is a local teaching transport, not A2A 1.0 conformance. At-least-once delivery requires idempotent side effects.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
