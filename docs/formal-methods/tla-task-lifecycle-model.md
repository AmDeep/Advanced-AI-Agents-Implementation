# TLA+ model: local task lifecycle

## Purpose and boundary

[`formal/AgentTaskLifecycle.tla`](../../formal/AgentTaskLifecycle.tla) is a finite abstract model for the local study adapter's task lifecycle. It models the `submitted`, `working`, `input-required`, `auth-required`, and terminal states; bounded artifact attachment; and revision increments on state/artifact updates.

It is **not** the official A2A protocol specification, and it does not model network bindings, authentication, push notifications, streaming, task history serialization, SQLite transaction semantics, concurrent task writers, or the full protocol's interoperability requirements. The official A2A specification remains the authority for interoperable implementations.

## Transition flow

```mermaid
stateDiagram-v2
    [*] --> submitted
    submitted --> working: Start
    submitted --> failed: Fail
    submitted --> canceled: Cancel
    submitted --> rejected: Reject
    working --> input_required: RequestInput
    working --> auth_required: RequestAuth
    input_required --> working: Resume
    auth_required --> working: Resume
    working --> completed: Complete
    working --> failed: Fail
    working --> canceled: Cancel
    working --> working: AttachArtifact (bounded)
```

The model allows artifact attachment only while a task is `working`, up to `MaxArtifacts`; the artifact set is frozen by completion. Terminal states have no outgoing state transitions in this model. This is a lifecycle abstraction; the Python adapter adds artifact-ID idempotency and optimistic revision checks.

## Invariants

- `TypeOK`: all state variables remain in their declared domains.
- `ArtifactsHaveBound`: artifact count never exceeds the configured bound.
- `TerminalStatesAreDefined`: terminal states are a subset of the declared state set.

These checks do not prove liveness or the Python implementation. The model is a useful review aid that must be matched to code with a refinement mapping and checked with a real model checker.

## Run with TLC

TLC is not bundled. With the TLA+ tools JAR installed:

```bash
export TLA2TOOLS_JAR=/path/to/tla2tools.jar
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -config formal/AgentTaskLifecycle.cfg formal/AgentTaskLifecycle.tla
```

The local validation verifies that the model/config artifacts exist and contain the expected definitions; it does **not** claim TLC execution. See also [the lease-queue model](tla-queue-model.md).
