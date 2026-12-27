# 17. Long-horizon reliability

![Executable workflow DAG](../figures/topics/long-horizon-reliability.png)

[Open SVG](../figures/topics/long-horizon-reliability.svg) · [Editable Graphviz source](../figures/topics/long-horizon-reliability.dot)

## Problem
Long-running agent tasks cross process restarts, transient service faults, duplicate delivery, timeouts, and partial completion. A reliable system needs retry budgets, circuit breaking, idempotency, and durable checkpoints.

## Implementation
`reliability.py` includes bounded retry helpers, `RetryPolicy` with retryable exception classes and exponential delay, a circuit breaker, a simple process-local idempotency ledger, process-local checkpoints, and SQLite-backed idempotency/checkpoint variants. The durable ledger persists JSON-compatible results and rejects concurrent in-progress keys. Durable checkpoint state survives re-instantiation.

## Run

```bash
python -m agentlab demo long-horizon-reliability
```

## Important delivery semantics
The SQLite idempotency ledger cannot guarantee exactly-once execution of arbitrary external side effects. A process may crash after a payment/API action succeeds but before the result is committed. Use destination-supported idempotency keys, transactional outbox/inbox, or a distributed transaction strategy where required.

## Failure modes
Retry storms, retrying permanent errors, thundering herds, half-completed side effects, stale checkpoints, duplicate message delivery, and circuit-breaker flapping. Retry policies must be bounded and selective.

## Production extension
Add randomized jitter, per-dependency budgets, retry-after support, request deadlines, cancellation, distributed circuit state, durable orchestration, reconciliation jobs, compensation/saga patterns, idempotency-key retention, and chaos testing at every persistence boundary.

## References
- [Google SRE Book: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [AWS Builders' Library: Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`17-long-horizon-reliability/README.md`](../../examples/topic-labs/17-long-horizon-reliability/README.md). Its [`scenario.json`](../../examples/topic-labs/17-long-horizon-reliability/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab long-horizon-reliability --output-dir reports/topic-labs/long-horizon-reliability
```

Primary references:
- [1](https://docs.temporal.io/durable-execution)
- [2](https://docs.temporal.io/design-patterns)
- [3](https://docs.langchain.com/oss/python/langgraph/persistence)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
