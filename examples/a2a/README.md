# A2A protocol study: domain model, task lifecycle and durable delivery

This folder separates three layers that are often conflated in agent-to-agent systems:

1. **Discovery and task domain:** a caller finds a specialist, creates a task, correlates it with a context, tracks status and consumes artifacts.
2. **Message delivery:** a worker receives a delivery envelope, with leases, retries, acknowledgement, idempotency and dead-letter handling.
3. **Protocol interoperability:** peers exchange official versioned structures over an agreed binding with authentication, authorization and streaming/push behavior.

## Local runnable reference

`agentlab.a2a.LocalA2AStore` persists local agent descriptors and a task lifecycle in SQLite. It demonstrates:

- capability-based discovery over declared capabilities;
- task IDs separated from context IDs;
- submitted, working, interrupted and terminal task states;
- guarded status transitions and optimistic revision checks;
- typed JSON artifacts with stable IDs and conflicting-ID rejection;
- context queries and task recovery after reopening the database.

`agentlab.orchestration.A2AMessageBus` and `PersistentMemory` are a **separate** subsystem for at-least-once delivery: stable message IDs, leases, retry, owner-checked acknowledgement and dead-letter inspection. Acknowledging a queue message does not imply that its delegated task is complete.

Run the reference:

```bash
python -m agentlab demo a2a
python -m agentlab topic-lab cross-session-a2a --output-dir reports/topic-labs/cross-session-a2a
python -m unittest tests.test_a2a_lifecycle -v
python scripts/validate_topic_lab_schemas.py
```

The demo outputs capability discovery, task state history, artifact count, context count, persistence after reopening, and queue deduplication/receipt results.

## Fixtures and schemas

- `local-agent-descriptor.json` is an example of the lab's local descriptor.
- `local-task-record.json` is an example of the lab's persisted task view.
- `agent-card-study-fixture.json` is an annotated study fixture only.
- `message.json` is the local queue envelope fixture.
- `schemas/local-agent-descriptor.schema.json` and `schemas/local-task-record.schema.json` describe local teaching structures, **not** the official A2A wire schemas.
- `schemas/a2a-envelope.schema.json` describes the local delivery envelope.

## Official protocol study

The released [A2A v1.0 specification](https://a2a-protocol.org/v1.0.0/specification) defines a canonical data model and binding-independent operations. Core concepts include Agent Cards, Messages and Parts, Tasks and TaskStatus, Artifacts, Context, extensions, streaming and push notifications. The released specification identifies Protocol Buffers as the canonical data model and requires protocol bindings to preserve functionally equivalent representations.

Before claiming interoperability, pin a released version and implement its official Agent Card schema, task/message/artifact model, operations, one protocol binding, authentication/security profile, and interoperability suite. The local adapter is not a partial protocol server: it has no public network endpoint, official wire serialization, credential exchange, streaming or conformance claim.

A2A and [MCP](https://modelcontextprotocol.io/specification/2026-07-28/basic) are complementary: A2A is for independent agents delegating and tracking work; MCP is for clients/agents accessing tools, resources and prompts exposed by servers.

## Production concerns not implemented here

- Authentication of caller and remote agent; authorization by tenant, capability, task and artifact.
- Official Agent Card discovery and endpoint validation; DNS rebinding and SSRF protections.
- Transport security, version negotiation, content-type negotiation and protocol error handling.
- Streaming status/artifact updates, push notification callback validation, back-pressure and resume.
- Distributed persistence, transactional outbox/inbox and cross-region failover.
- Payload limits, retention/deletion, audit policy and data-loss prevention.
- Compatibility testing against the official A2A release and independent implementations.

## References

- [A2A v1.0 specification](https://a2a-protocol.org/v1.0.0/specification)
- [A2A canonical project](https://github.com/a2aproject/A2A)
- [Google Cloud A2A overview](https://docs.cloud.google.com/agent-registry/a2a-protocol)
- [MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28/basic)
- [OpenAI Agents SDK multi-agent orchestration](https://openai.github.io/openai-agents-python/multi_agent/)
