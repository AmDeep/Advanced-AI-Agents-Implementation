# Known Limitations and Non-Goals

This file is intentionally explicit. A portfolio is stronger when it states the distance between a teaching implementation and a production system.

| Area | Implemented here | Not implemented / not proven |
|---|---|---|
| Agent swarms | In-process bounded parallel dispatch and deterministic result ordering | Distributed scheduling, autoscaling, fault domains, multi-tenant fairness |
| Persistent agents | SQLite session records and reusable role examples | Encryption at rest, tenant isolation, TTL enforcement, vector retrieval |
| Formal verification | Finite-state exploration, invariants, counterexample path | General program proof, unbounded-state proof, proof assistant kernel |
| Graders | Keyword rubric, held-out confusion metrics, trajectory score | Semantic truth, unbiased judges, inter-rater reliability, drift guarantees |
| CUA | Mock desktop with strict action schema and budgets | Real browser/desktop control, visual grounding, OS permission boundary |
| A2A | Local SQLite message store, leases, retry and DLQ | Full A2A protocol interoperability, remote discovery, auth, streaming |
| Sandbox | Temporary Python subprocess, timeout, bounded stdout/stderr, best-effort POSIX limits | Hostile-code safety, kernel namespace, seccomp, network denial, Windows Job Objects |
| Test-time compute | Best-of-N, self-consistency voting, adaptive stopping and bounded beam search under synthetic budgets/verifier scores | Model-specific inference scaling law, calibrated verifiers, faithful ToT/MCTS/LATS/s1 reproduction |
| Agent evaluations | Fixed datasets, repeated trials, category reports, Wilson interval, pass@k and exact synthetic terminal-state/side-effect assertions | Independent leaderboard, statistically powered generalization claim or validation of an external production system |
| RLVR / GRPO / PRM | Synthetic categorical policy update, rule reward and lexical PRM heuristic | Neural policy training, token-level gradients, distributed rollout, learned PRM |
| Continual learning | Replay-buffer retention illustration | Fine-tuning, catastrophic forgetting evaluation across large models |
| Software factory | Brief gate, multi-file write, AST parse and trusted unit tests | Safe execution of arbitrary generated code, dependency resolution, deployment pipeline |
| Harness | Token estimate, trace, limits, redaction | Exact tokenization, provider-specific billing reconciliation, OpenTelemetry backend |
| Spec-driven engineering | Python brief checks and versioned JSON contracts; topic-lab JSON Schemas are validated in development/CI | General schema-driven runtime validation for every generated application or formal requirements traceability platform |
| Graph/loop | In-process nodes, edges, guards, step cap | Durable distributed execution and exactly-once state transitions |
| Memory distillation | Repeated pattern candidate extraction with human review flag | Validated semantic memory, privacy guarantees, online learning |
| Long-horizon reliability | Retry policy, circuit breaker, checkpoint/idempotency patterns | Exactly-once external effects without destination support |
| Context engineering | Priority and protected-item compaction under approximate token estimates | Model tokenizer accuracy, retrieval quality guarantees |
| Routing | Capability, token-context and illustrative cost routing | Live price registry, provider health scoring, tokenizer parity |
| Groq integration | Optional chat completion adapter | Live request validation in network-restricted environments; production credentials/secrets lifecycle |

## Important interpretations

- Passing local tests means the checked-in contracts passed under the test runtime. It does not mean the system is secure or correct for unseen environments.
- The invoice workflow uses synthetic sample rows and business rules declared in its brief. It is not an accounting or financial audit system.
- SHA-256 manifests provide change detection, not digital signatures or proof that source data is truthful.
- A2A-like local queue messages are not a claim of full A2A conformance.
- A deterministic provider is a rule engine, not a language model.
- A successful Groq adapter import or configuration check is not evidence that a particular account/key/model can make live calls.
