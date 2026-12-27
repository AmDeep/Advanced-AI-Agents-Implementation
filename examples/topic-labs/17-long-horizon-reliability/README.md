# T17. Long-horizon reliability

## Why this pattern exists

Demonstrate transient retries, persisted checkpoints and idempotent side effects; document recovery when a crash occurs between external commit and local acknowledgement.

## End-to-end workflow

1. Split work into resumable, named steps.
2. Persist state and completion markers before advancing.
3. Apply bounded retries with exponential backoff and retryable-error classification.
4. Protect external effects with stable idempotency keys.
5. Use circuit breakers and dead-letter queues for exhausted failures.
6. On restart, reconcile uncertain external effects before replay.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Split work into resumable, named steps.]
  S1 --> S2[Persist state and completion markers before advancing.]
  S2 --> S3[Apply bounded retries with exponential backoff and retryable-err]
  S3 --> S4[Protect external effects with stable idempotency keys.]
  S4 --> S5[Use circuit breakers and dead-letter queues for exhausted failur]
  S5 --> S6[On restart, reconcile uncertain external effects before replay.]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/reliability.py`
- `src/agentlab/memory.py`

## Regression tests

- `tests/test_memory_reliability.py`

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
| `operation_executions` | `eq` | `1` |
| `retry_attempts` | `gte` | `2` |
| `resume_skips_completed_step` | `true` | `""` |

## Failure modes

- Retrying a non-idempotent action can double-charge or duplicate work.
- A checkpoint can lag behind an external side effect.
- A circuit breaker without observability hides outages.

## Controls and operating guidance

- Prefer durable workflow engines for production, such as Temporal.
- Use transactional outbox/inbox patterns or downstream idempotency.
- Define manual recovery and reconciliation runbooks.

## Primary references

- https://docs.temporal.io/durable-execution
- https://docs.temporal.io/design-patterns
- https://docs.langchain.com/oss/python/langgraph/persistence

## Run

From the repository root:

```bash
python -m agentlab topic-lab long-horizon-reliability --output-dir reports/topic-labs/long-horizon-reliability
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Local persistence illustrates retry and resume semantics; distributed workloads need transactional outbox/inbox, observability and operator recovery.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
