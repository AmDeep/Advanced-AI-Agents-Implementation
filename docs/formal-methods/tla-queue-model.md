# TLA+ model: leased message queue

## Purpose and boundary

[`formal/AgentQueue.tla`](../../formal/AgentQueue.tla) specifies a finite abstract queue with four message states: `pending`, `leased`, `processed`, and `dead`. A claim assigns one worker and consumes one attempt. Acknowledgement is only allowed for the worker holding the lease. Failure either returns the message to `pending` or moves it to `dead` when the configured attempt bound is reached. For the separate task lifecycle state machine, see the [task lifecycle TLA+ model](tla-task-lifecycle-model.md).

This model is intentionally narrower than A2A. It formalizes a reliability contract used by the portfolio's local SQLite-backed queue. It does not specify A2A Agent Cards, JSON-RPC, HTTP transports, authorization, artifacts, streaming, lease clocks, storage transactions, or the Python implementation's crash consistency.

## State and transition model

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> leased: Claim / attempts += 1
    leased --> processed: Acknowledge by lease owner
    leased --> pending: Fail before retry limit
    leased --> dead: Fail at retry limit
    processed --> [*]
    dead --> [*]
```

The model's `Spec` permits stuttering steps, as is conventional for TLA+ specifications. `Claim`, `Acknowledge`, and `Fail` are the only state-changing actions.

## Invariants

| Invariant | Engineering property |
|---|---|
| `TypeOK` | Every state variable remains within its declared finite type. |
| `TerminalHasNoOwner` | Processed/dead messages do not retain a lease owner. |
| `LeaseHasExactlyOneOwner` | A leased message has a worker owner; non-leased states have none. |
| `AttemptsNeverExceedBound` | Attempts are always between zero and `MaxAttempts`. |

These are safety invariants: the checker looks for reachable states that violate them. This finite model does not prove liveness, fairness, real-time lease expiry, or the correctness of arbitrary Python code. In particular, liveness claims need explicit fairness and environmental assumptions.

## Run with TLC

TLC is not bundled. Install or obtain the TLA+ tools distribution from the [official TLA+ tools page](https://lamport.azurewebsites.net/tla/tools.html), then run:

```bash
# Set this to the path of your downloaded tla2tools.jar.
export TLA2TOOLS_JAR=/path/to/tla2tools.jar
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -config formal/AgentQueue.cfg formal/AgentQueue.tla
```

PowerShell:

```powershell
$env:TLA2TOOLS_JAR = "C:\path\to\tla2tools.jar"
java -cp $env:TLA2TOOLS_JAR tlc2.TLC -config formal/AgentQueue.cfg formal/AgentQueue.tla
```

A successful TLC invocation should report that no invariant violations were found for the finite constants in `AgentQueue.cfg`. The checked-in local validation does **not** claim TLC ran, because the external JAR is intentionally not vendored. The Python finite-state explorer is separately runnable with:

```bash
python -m agentlab demo formal-verification
python -m agentlab topic-lab formal-verification --output-dir reports/topic-labs/formal-verification
```

## Review checklist before production use

1. Match the model's transitions to the actual storage transaction boundaries.
2. Add lease-expiry and reclaim transitions, including clock assumptions.
3. State the idempotency contract for external side effects; at-least-once delivery alone cannot prevent duplicate effects.
4. Model worker crashes between side effect and acknowledgement.
5. Add tenant isolation and authorization assumptions if messages cross trust boundaries.
6. Check liveness separately and state fairness assumptions explicitly.
7. Keep the model and implementation tests traceable through a reviewed refinement mapping.

## Related implementation

- Python state explorer: [`src/agentlab/verification.py`](../../src/agentlab/verification.py)
- Durable queue: [`src/agentlab/memory.py`](../../src/agentlab/memory.py) and [`src/agentlab/orchestration.py`](../../src/agentlab/orchestration.py)
- Regression suites: [`tests/test_verification_edges.py`](../../tests/test_verification_edges.py) and [`tests/test_memory_reliability.py`](../../tests/test_memory_reliability.py)
- Research anchors: [TLA+](https://lamport.azurewebsites.net/tla/tla.html), [TLA+ Examples](https://github.com/tlaplus/Examples), [Apalache](https://apalache-mc.org/docs/apalache/index.html)
