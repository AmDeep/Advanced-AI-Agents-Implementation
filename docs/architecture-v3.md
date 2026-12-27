# Agent Systems Lab architecture v3

This document describes the separation of concerns used by the portfolio's reference implementations. It is an engineering architecture for local reproducibility and extension; it does not imply that every adapter is production hardened or that the system is a distributed orchestrator.

![Platform architecture](figures/system-architecture.svg)

## 1. Logical planes

| Plane | Responsibilities | Main packages | Trust boundary |
|---|---|---|---|
| Experience / API | CLI, authenticated local control plane, application requests | `agentlab.cli`, `agentlab.control_plane`, `agentlab.use_cases` | Request schema, local bearer token, operator identity |
| Orchestration | Workflow DAGs, agent selection, handoffs, retries, compensation | `agentlab.engine`, `agentlab.orchestration`, `agentlab.topic_projects` | Workflow contracts, bounded concurrency, deadlines |
| Policy / authorization | Tool allowlists, approval grants, resource budgets, CUA action policy | `agentlab.engine.security`, `agentlab.browser_cua.policy`, application policy modules | Deny-by-default, exact-argument grants, capability scopes |
| Execution / compute | Tool adapters, local browser, subprocess runner, package factory | `agentlab.browser_cua`, `agentlab.software_factory`, sandbox packages | Process boundary is weaker than VM/container isolation |
| State / coordination | SQLite task store, checkpoint journal, idempotency and memory | `agentlab.engine.journal`, `agentlab.a2a`, memory modules | Durable local state; no distributed consensus |
| Evaluation / governance | Dataset management, graders, trajectory scoring, benchmark harness | `agentlab.evaluation_workbench`, `agentlab.benchmarking`, verification packages | Holdout separation, grader calibration, risk thresholds |
| Telemetry / evidence | Event sinks, traces, manifests, reports and visualizations | `agentlab.engine.telemetry`, `agentlab.software_factory.artifacts`, `agentlab.visualization` | Append-only journal and artifact hash checks |

## 2. End-to-end execution path

```mermaid
flowchart TD
  A[CLI or API request] --> B[Schema and policy validation]
  B --> C[Create run ID and journal]
  C --> D[Build validated workflow DAG]
  D --> E[Resolve agent capabilities]
  E --> F[Plan bounded step]
  F --> G{Tool requires approval?}
  G -- Yes --> H[Validate signed grant against exact arguments]
  H --> I[Execute through policy broker]
  G -- No --> I
  I --> J[Persist step result and event]
  J --> K{Workflow complete?}
  K -- No --> F
  K -- Yes --> L[Grade output and trajectory]
  L --> M[Apply release / review gate]
  M --> N[Seal report and artifact manifest]
```

Each stage has an explicit contract. A workflow step cannot directly bypass the tool broker; durable output is stored with a run-scoped idempotency key; evaluation is distinct from generation; and artifact sealing happens after the acceptance policy has made its decision.

## 3. Tool authorization sequence

```mermaid
sequenceDiagram
  participant A as Agent
  participant P as Policy Broker
  participant O as Operator Approval Service
  participant T as Tool Adapter
  participant J as Journal
  A->>P: invoke(tool, typed arguments)
  P->>P: check tool allowlist and role
  alt approval required
    P-->>A: approval required
    O->>O: issue grant for exact arguments + expiry
    A->>P: invoke(tool, arguments, grant)
    P->>P: verify signature, scope, digest, expiry, nonce
  else low-risk action
    P->>P: apply action policy
  end
  P->>T: execute approved operation
  T-->>P: structured result
  P->>J: record decision and result digest
  P-->>A: structured result
```

The portfolio's in-process approval broker is a demonstration of the policy contract, not a complete enterprise identity or signing infrastructure. A production deployment needs managed keys, trusted identity, revocation, durable nonce storage, audit export and an operator approval UI.

## 4. Long-horizon recovery path

```mermaid
stateDiagram-v2
  [*] --> Created
  Created --> Running
  Running --> Checkpointed: durable step boundary
  Checkpointed --> Running: resume with same run id
  Running --> WaitingApproval: side effect gated
  WaitingApproval --> Running: valid one-time grant
  Running --> Retrying: retryable failure
  Retrying --> Running: attempts remain
  Retrying --> Failed: budget exhausted
  Running --> Compensating: non-retryable downstream failure
  Compensating --> Failed: compensation recorded
  Running --> Evaluating: workflow completed
  Evaluating --> Succeeded: acceptance policy passes
  Evaluating --> Rejected: grader / policy fails
```

The local workflow engine stores checkpoints and event history in SQLite. It does not claim crash consistency across multiple distributed workers, database replication, consensus, or exactly-once execution of external side effects. External calls require idempotency support or reconciliation and compensation.

## 5. Evidence and observability model

Each runnable application should emit, as applicable:

- normalized input and policy version (without secrets or raw PII);
- run ID, workflow version and environment metadata;
- lifecycle events with monotonically increasing sequence numbers;
- step-level status, retry count, elapsed time and structured error code;
- tool call identifiers, authorization decisions and idempotency keys (never secret values);
- model/provider usage including token and estimated cost metadata when available;
- evaluation results, risk slices and human-review decisions;
- output artifacts and a checksum manifest.

The SQLite journal is the local source of truth. Telemetry sinks are secondary exports; their failure is recorded but does not silently change workflow state. A SHA-256 manifest detects changed files but does not authenticate the artifact producer. Production signing should use a managed trust root.

## 6. Architecture decision records

| Decision | Choice in this portfolio | Why | Revisit when |
|---|---|---|---|
| Offline-first default | Deterministic reference providers | Reviewers can run the whole portfolio without credentials | Measuring model/provider behaviour |
| Local workflow store | SQLite | Small, inspectable and easy to test | Multi-host workers or high write concurrency |
| Workflow scheduling | Validated DAG + bounded executor | Clear dependencies and deterministic acceptance | Long-running distributed workflows |
| Agent memory | Explicit scopes and provenance | Prevent accidental promotion of untrusted memory | Memory retrieval quality is measured on longitudinal data |
| Computer use | Semantic accessibility locators | More stable and auditable than arbitrary coordinates | Visual-grounded actions are required and tested |
| Sandbox | Explicit subprocess limitations | Honest portable reference | Untrusted workloads require VM/microVM boundary |
| Grading | Calibrate, freeze, hold out | Reduce grader overfitting | Human-labelled production evaluation available |
| A2A | Local task study adapter | Demonstrate lifecycle and durability separately from wire protocol | Full protocol interoperability is required |

## 7. Extension seams

The next adapters should preserve the interfaces rather than leak provider-specific details into the workflow engine:

- `ModelProvider`: structured generation, streaming, usage, retries and capability declaration.
- `ToolAdapter`: typed input/output schema, risk metadata and idempotency support.
- `CheckpointStore`: append-only events, step result persistence, compare-and-swap revisions.
- `AgentTransport`: authenticated discovery, task lifecycle, artifacts and cancellation.
- `ExecutionBackend`: local subprocess for trusted demos; container or microVM for untrusted code.
- `EvaluationBackend`: fixed datasets, grader versions, calibrated thresholds and immutable holdout splits.
- `TelemetryExporter`: OTLP or another collector without becoming the system of record.

See [production readiness](operations/production-readiness-matrix.md), [CUA deployment](operations/cua-deployment.md), [sandbox deployment](operations/sandbox-deployment.md), and the [research implementation map](research/reference-implementation-map.md).
