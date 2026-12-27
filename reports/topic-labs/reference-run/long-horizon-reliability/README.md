# Long-horizon reliability — execution evidence

- **Status:** passed
- **Run ID:** `cd7863c4-2215-47f7-8304-da1192b719b1`
- **Topic:** `T17`
- **Reference demo:** `long-horizon-reliability`
- **Runtime:** 0.771 ms
- **Acceptance:** 3/3

## Objective

Demonstrate transient retries, persisted checkpoints and idempotent side effects; document recovery when a crash occurs between external commit and local acknowledgement.

## End-to-end flow

1. Split work into resumable, named steps.
2. Persist state and completion markers before advancing.
3. Apply bounded retries with exponential backoff and retryable-error classification.
4. Protect external effects with stable idempotency keys.
5. Use circuit breakers and dead-letter queues for exhausted failures.
6. On restart, reconcile uncertain external effects before replay.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `operation_executions` | `eq` | `1` | `1` | PASS |
| `retry_attempts` | `gte` | `2` | `3` | PASS |
| `resume_skips_completed_step` | `true` | `true` | `true` | PASS |

## Implementation map

- `src/agentlab/reliability.py`
- `src/agentlab/memory.py`

## Regression tests

- `tests/test_memory_reliability.py`

## Failure modes and controls

- Failure: Retrying a non-idempotent action can double-charge or duplicate work.
- Failure: A checkpoint can lag behind an external side effect.
- Failure: A circuit breaker without observability hides outages.
- Control: Prefer durable workflow engines for production, such as Temporal.
- Control: Use transactional outbox/inbox patterns or downstream idempotency.
- Control: Define manual recovery and reconciliation runbooks.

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

Local persistence illustrates retry and resume semantics; distributed workloads need transactional outbox/inbox, observability and operator recovery.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
