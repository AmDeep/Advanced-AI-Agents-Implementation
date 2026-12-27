# System Architecture and Contracts

## 1. Scope

Agent Systems Lab is a single-host Python reference implementation for studying agent orchestration, tool governance, memory, verification, evaluation, training mechanics, and long-running workflows. It is deliberately divided into small replaceable modules. The code favours standard-library reproducibility over hidden infrastructure.

It is **not** a distributed production agent platform. The SQLite queue is single-host, the CUA is a mock, the subprocess runner is not hostile-code isolation, and the learning examples do not train neural networks. See [Known Limitations](known-limitations.md) and the [Threat Model](security-threat-model.md).

## 2. Component map

```mermaid
flowchart TD
  Brief[Project brief / request] --> Specs[Brief validation]
  Specs --> Harness[Harness and budgets]
  Harness --> Router[Model and token router]
  Router --> Provider[Deterministic or optional Groq provider]
  Harness --> Tools[Typed tool registry and policy]
  Tools --> Adapters[Read / transform / CUA / sandbox adapters]
  Harness --> Swarm[Agent swarm and graph workflow]
  Swarm <--> A2A[Local agent directory + task/context/artifact store]
  A2A <--> Queue[Separate SQLite delivery queue with leases]
  Queue <--> Memory[Session memory and checkpoints]
  Tools --> Verify[Contracts and invariant checker]
  Swarm --> Graders[Rubric / meta / trajectory graders]
  Verify --> Eval[Benchmark and evaluation suite]
  Graders --> Eval
  Eval --> Obs[Traces, metrics, logs and hashes]
  Memory --> Obs
  Obs --> Artifacts[Reports and artifact bundle]
```

## 3. Runtime flow

1. **Intake:** load a `ProjectBrief`, validate required fields, identify non-goals, and check input-file shape.
2. **Plan:** create bounded tasks and role-specific agents. The orchestrator returns results in input order, even when agents run concurrently.
3. **Govern:** each tool call resolves to a registered `ToolSpec`; the allowlist and risk policy are checked before typed arguments reach the handler.
4. **Execute:** call provider, tool, graph node, mock CUA, or trusted sample subprocess under explicit limits.
5. **Coordinate:** discover a local capability descriptor, create a task with a task ID and context ID, update its guarded lifecycle, and attach artifacts. Separately, send delivery envelopes through the durable SQLite queue. Queue acknowledgement is not task completion; delivery is at-least-once, so handlers must be idempotent.
6. **Persist:** write session episodes, task/context/artifact records, checkpoints, idempotency results, and trace events. Session IDs are explicit; no implicit cross-user memory exists.
7. **Verify:** run executable postconditions, finite-state invariants, rubric checks, trajectory checks, acceptance checks, and repeated evaluation cases.
8. **Report:** write structured results, human-readable summaries, SQLite state, and SHA-256 hashes of all declared run artifacts.

## 4. Core interfaces

| Interface | Purpose | Current reference implementation | Replacement seam |
|---|---|---|---|
| `ModelProvider.complete(messages, max_tokens)` | Text inference | `DeterministicProvider`, optional `GroqProvider` | Provider SDK / self-hosted endpoint |
| `AgentTask` / `AgentResult` | Typed task dispatch | `AgentSwarm` | Distributed worker scheduler |
| `ToolSpec` | Tool contract, risk, handler | `ToolRegistry` | MCP/REST/queue adapter plus policy engine |
| `PersistentMemory` | Session episodes and delivery queue | SQLite | PostgreSQL, durable queue, encrypted store |
| `LocalA2AStore` | Local discovery, task/context lifecycle and artifacts | SQLite study adapter | Official A2A client/server, protocol binding, authenticated directory and durable task service |
| `GraphWorkflow` | Explicit graph/loop | In-process nodes and guarded edges | Durable workflow engine |
| `EvaluationSuite` / `BenchmarkRunner` | Repeatable tests | Deterministic case runner | Versioned eval platform |
| `RunRecorder` | Event trace | JSONL | OpenTelemetry exporter |

## 5. Persistence model

### Memory table

Session memories are append-only records keyed by `session_id`, `kind`, and creation order. The caller owns session scope and retention policy. Stored content must be treated as **untrusted context**, not instructions. Distillation emits candidates; it does not automatically promote semantic facts.

### Task and message tables

`LocalA2AStore` persists capability descriptors and task rows. A task has a stable `task_id`, a separate `context_id`, state, input message, artifact list, status history, metadata and revision. State updates use a transaction and optional expected revision to reject stale writers. This is a local domain-model study adapter, not the official A2A Task schema or a network endpoint.

`PersistentMemory` stores delivery envelopes with a stable `message_id`, sender, recipient, JSON payload, status, attempt count, lease owner, lease expiry, last error, and processed time. Claiming uses a transaction (`BEGIN IMMEDIATE`) so only one worker leases a pending message at a time. Queue acknowledgement is independent of the task's lifecycle state.

Delivery semantics are at-least-once. If a worker applies an external effect and crashes before acknowledging, the message can be delivered again. Exactly-once effects require destination-side idempotency keys or a transactional outbox/inbox protocol.

### Checkpoints and idempotency

`SQLiteCheckpointStore` stores JSON-compatible workflow state by workflow and step. `SQLiteIdempotencyLedger` persists completed values and detects in-progress duplicate keys. Its documented crash window means the ledger alone cannot guarantee exactly-once external effects.

## 6. Policy and tool-call lifecycle

```mermaid
flowchart TD
  Request[Tool request] --> Registered{Tool registered?}
  Registered -- no --> Deny[Deny]
  Registered -- yes --> Allowlist{In allowlist and not denied?}
  Allowlist -- no --> Deny
  Allowlist -- yes --> Risk{High risk?}
  Risk -- yes --> Approval{Explicit approval?}
  Approval -- no --> Hold[Require approval]
  Approval -- yes --> Schema[Validate arguments]
  Risk -- no --> Schema
  Schema --> Valid{Valid types and fields?}
  Valid -- no --> Reject[Reject without handler call]
  Valid -- yes --> Run[Run handler]
  Run --> Trace[Record result and redact secrets]
```

The registry is a local policy gate, not a security boundary against malicious Python handlers. A production adapter must enforce identity, authorization, scopes, network policy, timeouts, idempotency, audit retention, and kill switches outside the agent process.

## 7. Evaluation and evidence levels

- **Unit test:** one function or class contract.
- **Integration test:** two or more components interact with controlled inputs.
- **End-to-end test:** a declared brief and sample files produce a full artifact bundle.
- **Benchmark:** repeated calls against versioned cases report pass rates and a Wilson interval.
- **Live-provider smoke test:** checks current network, credentials, provider model access, and current provider behavior. It is optional and must not make offline CI flaky.

Every result should be labelled as deterministic, simulated, synthetic, external benchmark, or live-provider evidence. Do not blend those categories in a single accuracy claim.

## 8. Configuration and extension policy

`configs/default.json` is the documented offline baseline. `configs/groq.example.json` shows environment-variable indirection for the optional provider. JSON schemas under `schemas/` document input/output shapes; runtime Python validation remains authoritative in this package.

When adding a component:

1. Define its contract and failure modes first.
2. Keep policy checks outside the model-generated content.
3. Bound steps, retries, token use, bytes, wall time, and worker count.
4. Add deterministic fixtures and negative tests.
5. Emit evidence that can be replayed independently.
6. Document what the implementation does not guarantee.
