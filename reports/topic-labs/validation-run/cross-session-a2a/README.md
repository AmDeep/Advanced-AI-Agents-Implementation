# Cross-session coordination and A2A — execution evidence

- **Status:** passed
- **Run ID:** `b4dd6931-177f-4e7f-be5e-d924f4aed008`
- **Topic:** `T06`
- **Reference demo:** `a2a`
- **Runtime:** 21.505 ms
- **Acceptance:** 10/10

## Objective

Discover a local specialist by declared capability, create and persist a correlated task, exercise guarded task lifecycle and artifact handling, and separately verify durable at-least-once message delivery, duplicate rejection, retry and dead-letter semantics.

## End-to-end flow

1. Register a versioned local capability descriptor and discover a matching specialist.
2. Create a task with a task ID and context ID; persist the request message and metadata.
3. Advance the task through submitted and working states using guarded revision checks.
4. Attach a typed result artifact with stable identity and conflict-safe duplicate handling.
5. Complete the task and reopen the store to verify task, context, history and artifact persistence.
6. Send a separate coordination envelope through the leased message queue and reject duplicate identity reuse.
7. Acknowledge only after processing; retain retry and dead-letter paths for worker failures or expired leases.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `first_send_accepted` | `true` | `true` | `true` | PASS |
| `duplicate_rejected` | `true` | `true` | `true` | PASS |
| `received_count` | `eq` | `1` | `1` | PASS |
| `agent_discovered` | `true` | `true` | `true` | PASS |
| `task_created` | `true` | `true` | `true` | PASS |
| `task_final_state` | `eq` | `"completed"` | `"completed"` | PASS |
| `artifact_count` | `eq` | `1` | `1` | PASS |
| `context_task_count` | `eq` | `1` | `1` | PASS |
| `task_persisted_after_store_reopen` | `true` | `true` | `true` | PASS |
| `task_state_history` | `len_eq` | `3` | `3` | PASS |

## Implementation map

- `src/agentlab/a2a.py`
- `src/agentlab/memory.py`
- `src/agentlab/orchestration.py`

## Regression tests

- `tests/test_a2a_lifecycle.py`
- `tests/test_memory_reliability.py`
- `tests/test_memory_orchestration.py`

## Failure modes and controls

- Failure: A local domain-model adapter is not A2A v1.0 wire-protocol conformance.
- Failure: Task lifecycle and message delivery are separate state machines; conflating them creates invalid assumptions.
- Failure: At-least-once delivery can duplicate side effects after a crash between side effect and acknowledgement.
- Failure: Reusing task, message or artifact IDs with different content must fail closed.
- Failure: Context IDs correlate work but must not replace tenant identity or authorization boundaries.
- Failure: A task in a terminal state cannot be reopened without creating a new task or explicit protocol-level continuation.
- Control: Use a task ID for a unit of work and a context ID for related interactions; do not treat either as authentication.
- Control: Validate capability descriptors and pin protocol versions before connecting to remote agents.
- Control: Keep task-state transitions guarded and revision-aware; persist an append-only status history.
- Control: Attach artifacts only to valid task states and reject conflicting artifact ID reuse.
- Control: Use transactional outbox/inbox patterns or downstream idempotency for external side effects.
- Control: Implement official Agent Cards, Parts/Artifacts, task operations, protocol bindings, streaming, push updates and security when claiming interoperability.

## Artifacts

- `scenario.json`: exact input scenario and acceptance contract.
- `workflow.json`: ordered process contract, code/test anchors and execution boundary.
- `run.json`: run metadata and evidence boundary.
- `result.json`: complete deterministic reference-demo output.
- `acceptance.json`: expected/actual acceptance values.
- `events.jsonl`: ordered lifecycle events, including the recorded workflow contract (not a provider/model token trace).
- `metrics.json`: runtime and acceptance metrics.
- `README.md`: this human-readable run report.
- `artifact_manifest.json`: SHA-256 and byte length for the other artifacts.

## Runtime and evidence boundary

The local SQLite adapter demonstrates capability discovery, task/context/artifact persistence and a separate at-least-once message queue. It is not A2A 1.0 protocol conformance: no official wire bindings, authentication exchange, streaming, push notification, or interop suite is implemented.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
