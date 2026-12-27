# 06. Cross-session coordination and Agent-to-Agent (A2A)

![Executable workflow DAG](../figures/topics/cross-session-a2a.png)

[Open SVG](../figures/topics/cross-session-a2a.svg) · [Editable Graphviz source](../figures/topics/cross-session-a2a.dot)

## Why this topic is more than a message queue

A reliable agent network has multiple distinct concepts that must not be collapsed:

- **Discovery:** find an agent that declares the capability needed for a task.
- **Message:** transport one communication turn and its typed content/parts.
- **Task:** track a unit of delegated work through an asynchronous lifecycle.
- **Context:** correlate multiple related interactions without treating the context ID as an identity or authorization token.
- **Artifact:** preserve typed outputs produced by a task.
- **Delivery:** survive worker crashes, duplicate delivery, retries and lost acknowledgements.
- **Security and transport:** authenticate peers, authorize actions, negotiate protocol/version/binding, and secure the endpoint.

The official [A2A v1.0 specification](https://a2a-protocol.org/v1.0.0/specification) defines a canonical data model (including tasks, messages, parts and artifacts) and protocol bindings. Task states include submitted, working, completed, failed, canceled, input-required, rejected and auth-required. The reference implementation below borrows a subset of these domain concepts for education; it does not implement the official wire schemas or transport bindings.

## End-to-end flow

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant D as Agent directory
    participant T as Task store
    participant Q as Durable message queue
    participant W as Worker agent
    O->>D: Discover capability invoice.validate
    D-->>O: Candidate descriptor + declared modes
    O->>T: Create task(taskId, contextId, request)
    T-->>O: submitted + revision 0
    O->>Q: Enqueue stable messageId
    Q->>W: Lease envelope (at-least-once)
    W->>T: submitted -> working
    W->>T: Attach result artifact
    W->>T: working -> completed
    W->>Q: Acknowledge after side effect
    O->>T: Read task/context/artifacts after restart
```

The queue and task store represent different state machines. A message can be delivered while the task is still working, and queue acknowledgement does not mean task completion. Task IDs identify work; context IDs group related tasks; message IDs protect delivery; artifact IDs protect result identity.

## What runs in this repository

### Local capability directory and task store

`src/agentlab/a2a.py` provides `AgentDescriptor` and `LocalA2AStore`:

1. `register_agent()` stores a local descriptor with declared capabilities and I/O modes.
2. `discover(capability)` returns matching agents in deterministic ID order.
3. `create_task(task_id, context_id, input_message)` persists a new `submitted` task.
4. `transition_task()` enforces allowed transitions and optional optimistic revision checks.
5. `add_artifact()` allows typed JSON artifacts only while a task is working; reusing an artifact ID with changed content is rejected, and completion freezes the artifact set.
6. `get_task()` and `list_context_tasks()` recover task history and artifacts after reopening SQLite.

The status history is append-only through this API. Terminal states cannot be reopened. Interrupted states (`input-required` and `auth-required`) can resume to `working` after the caller resolves the interruption; an auth-required status does not itself authenticate anyone.

### Durable delivery queue

`PersistentMemory` plus `A2AMessageBus` provide a separate SQLite queue with unique message IDs, leases, retries, owner-checked acknowledgement and dead letters. Delivery is **at least once**, not exactly once. A process may complete an external side effect and crash before acknowledgement; use an external idempotency key, transactional outbox/inbox or reconciliation workflow.

## Run and inspect

```bash
python -m agentlab demo a2a
python -m agentlab topic-lab cross-session-a2a --output-dir reports/topic-labs/cross-session-a2a
python -m unittest tests.test_a2a_lifecycle -v
python scripts/validate_topic_lab_schemas.py
```

The demo output shows capability discovery, task state history, persisted artifact count, context task count, duplicate message rejection and queue receipt count. The topic lab has explicit acceptance checks for each of those outcomes.

## Contracts and fixtures

- `schemas/local-agent-descriptor.schema.json` and `examples/a2a/local-agent-descriptor.json` describe the local descriptor, not an official AgentCard.
- `schemas/local-task-record.schema.json` and `examples/a2a/local-task-record.json` describe the local persisted task shape, not the official A2A protobuf/JSON binding.
- `schemas/a2a-envelope.schema.json` covers the portfolio's local delivery envelope.
- `examples/topic-labs/06-cross-session-a2a/scenario.json` is the machine-readable acceptance contract.
- `tests/test_a2a_lifecycle.py` tests discovery, state changes, optimistic concurrency, artifact idempotency/conflicts, persistence and invalid transitions.
- `tests/test_memory_reliability.py` tests lease ownership, duplicate message IDs, retry, expiry and dead-letter behavior.

## Protocol interoperability checklist

Before calling a remote integration A2A-compliant, pin and implement the selected official release end to end:

| Concern | A2A-compatible implementation work | Local portfolio status |
|---|---|---|
| Agent discovery | Official Agent Card structure, well-known/registry discovery, version/capability negotiation | Local descriptor + capability filter only |
| Canonical data model | Official Message, Part, Task, TaskStatus and Artifact schemas | Simplified local Python/JSON objects |
| Task operations | Official send/get/cancel operations and lifecycle semantics | Local SQLite task state machine |
| Protocol binding | Selected JSON-RPC, gRPC or HTTP+JSON binding, correct error envelopes | No network endpoint |
| Streaming / push | Status and artifact updates with resume/back-pressure rules | Not implemented |
| Authentication | Declared auth schemes, credential acquisition, audience/scope checks and transport security | No peer authentication |
| Authorization | Per-agent and per-task policy; tenant isolation; artifact access checks | Local demo metadata only |
| Reliability | Idempotency, replay protection, persistence, retry policy and delivery semantics | Queue lease/retry/dead-letter plus local task revision checks |
| Interoperability | Official schema suite, reference client/server tests and negative conformance tests | Not run; no conformance claim |

A2A and [MCP](https://modelcontextprotocol.io/specification/2026-07-28/basic) solve complementary problems: A2A is about delegating work between independent agents, while MCP describes application-to-server access to tools, resources and prompts. Do not use an MCP tool server as a substitute for agent task interoperability.

## Research references

- [A2A v1.0 specification](https://a2a-protocol.org/v1.0.0/specification)
- [A2A canonical project and implementations](https://github.com/a2aproject/A2A)
- [Google Cloud A2A overview](https://docs.cloud.google.com/agent-registry/a2a-protocol)
- [MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28/basic)
- [OpenAI Agents SDK orchestration patterns](https://openai.github.io/openai-agents-python/multi_agent/)

## Production extension

Add an official protocol adapter rather than extending the local study schema into a pseudo-standard. Place network transport behind a typed client/server interface; verify canonical schema compatibility; authenticate and authorize every peer and artifact read; propagate trace/correlation IDs; support task polling/streaming/push as selected; enforce timeouts, quotas and payload limits; and run official interoperability tests. Keep durable delivery and task lifecycle as separate subsystems.

## Evidence boundary

This is a single-host SQLite study adapter. It demonstrates selected concepts and local invariants, not A2A protocol conformance, distributed consistency, peer identity, authenticated transport, or production multi-tenant isolation.
