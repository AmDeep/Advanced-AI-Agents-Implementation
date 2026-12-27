# Topic guide and implementation notes

This guide explains what each demo is designed to teach, where to start reading, and what a production implementation would need beyond the reference.

## 1. Agent swarms

Start at `orchestration.AgentSwarm`. A swarm is modelled as role-specialized workers receiving independent tasks, running concurrently, and returning results in the original task order. Each worker is failure-isolated. This illustrates fan-out/fan-in; it intentionally does not imply that adding agents always improves quality. Real swarms need task allocation policies, communication budgets, conflict resolution, shared artifact protocols, and measured coordination overhead.

Run: `python -m agentlab.cli demo swarm`

## 2. Persistent agents

`PersistentAgent` reloads recent episodic records before each task, while `PersistentMemory` stores those records in SQLite. Reopening both models a process restart or a new user session. Metadata is JSON, and retrieval is scoped by session ID. Production memory needs TTLs, encryption, tenant isolation, deletion/export workflows, vector/keyword hybrid retrieval, memory provenance, and policies for avoiding sensitive data retention.

Run: `python -m agentlab.cli demo persistent-agents`

## 3. Formal verification

`verification.verify_state_invariants` performs breadth-first enumeration of a finite transition system. It checks each reachable state against predicates and emits a shortest transition trace when it finds a counterexample. The state model must be finite and the transition function must be complete for the properties being checked. This is model checking, not a proof that arbitrary Python source is correct.

Run: `python -m agentlab.cli demo formal-verification`

## 4. Graders and meta-verification

`RuleBasedGrader` is a transparent first-level rubric. `MetaGrader` evaluates it on labelled calibration examples. The point is that graders are software and can be wrong: their false-positive/false-negative rates should be measured, and high-impact decisions should combine independent checks, deterministic tests, human review, and confidence intervals. A rule grader is intentionally not marketed as a semantic judge.

Run: `python -m agentlab.cli demo graders`

## 5. Computer-use agents (CUA)

`CUAAgent` follows observe → plan → act, recording every phase. `MockDesktop` defines a very small allowlist and rejects unknown actions. This makes the control loop and action validation runnable without granting access to a real machine. A live CUA adapter should add visual grounding, element identity checks, permission scoping, sensitive-field protections, user confirmations, rate limits, audit logs, and a hard stop.

Run: `python -m agentlab.cli demo cua`

## 6. Cross-session and A2A coordination

`A2AMessageBus` persists messages in SQLite. Message IDs are idempotency keys; agents can receive pending envelopes in another process and acknowledge them after successful handling. This is a compact demonstration of durable handoff. Production A2A transports need schema/version negotiation, identity, authentication, authorization, delivery guarantees, replay protection, observability, and dead-letter queues.

Run: `python -m agentlab.cli demo a2a`

## 7. Agent sandboxes

`ProcessSandbox` starts each snippet in a temporary directory with isolated Python mode, a restricted environment, output limits, and a timeout. It demonstrates lifecycle and failure boundaries only. It is not secure against hostile code. Production isolation requires OS/container/VM boundaries, non-root execution, no secrets, filesystem quotas, memory/CPU limits, syscall restrictions, and network egress controls.

Run: `python -m agentlab.cli demo sandbox`

## 8. Test-time computer scaling

`scaling.best_of_n` spends a fixed budget sampling candidates, scores them with a separate verifier, and chooses the highest-scoring candidate. It makes the inference-time trade-off measurable: more attempts consume more compute. Real systems should report candidate count, latency, token spend, verifier quality, and pass@k / best-of-n curves, not only selected answer quality.

Run: `python -m agentlab.cli demo test-time-scaling`

## 9. Agent evaluations and trajectory grading

`EvaluationSuite` executes named cases and gives machine-readable pass/fail outcomes. `TrajectoryGrader` scores each intermediate action/observation pair, distinguishing tool failure, missing evidence, and incorrect terminal content. Evaluation sets should be versioned, stratified, resistant to leakage, and include hard negatives and failure taxonomy.

Run: `python -m agentlab.cli demo trajectory-grading`

## 10. RLVR, GRPO, and process reward models

`ToyGRPOTrainer` uses group-relative reward normalization over a two-action categorical policy. A verifiable synthetic reward makes the policy move toward the correct action. `ProcessRewardModel` scores intermediate reasoning actions with a transparent heuristic. This is a pedagogical tabular experiment, not neural policy training, an optimized PPO/GRPO stack, or a validated reward model. Serious work requires a frozen task distribution, reward hacking analysis, policy/reference KL control, clipping details, reproducible rollout sampling, and held-out evaluations.

Run: `python -m agentlab.cli demo grpo`

## 11. Continual learning

`ContinualLearner` tracks task-target pairs and a bounded replay buffer. The demo measures retention against an earlier task set after new tasks arrive. Production continual learning also needs drift detection, data governance, replay sampling strategies, task boundaries, rollback, and monitoring for catastrophic forgetting or privacy leakage.

Run: `python -m agentlab.cli demo continual-learning`

## 12. Software factories / dark factories

`SoftwareFactory` validates a structured brief, emits a constrained code artifact, parses it, executes an acceptance check, and records each gate. It is a small, transparent spec-to-artifact pipeline. A factory that generates arbitrary code needs much stronger isolation, dependency pinning, provenance, SAST, license checks, property tests, mutation tests, package reproducibility, human approval gates, and supply-chain attestation.

Run: `python -m agentlab.cli demo software-factory`

## 13. Harness engineering

`AgentHarness` centralizes model invocation, token budget checks, and telemetry. The harness is the control plane around an agent: it constrains resources and records what happened. A production harness would also include structured tool schemas, policy middleware, concurrency limits, tracing IDs, spend accounting, secret redaction, and model fallback.

Run: `python -m agentlab.cli demo harness`

## 14. Spec-driven / brief engineering

`ProjectBrief` makes the objective, constraints, acceptance criteria, non-goals, and risks explicit. The validator rejects incomplete or ambiguous briefs before implementation starts. Acceptance criteria should be observable and automated wherever possible; vague statements such as “works well” should be replaced by measurable outcomes.

Run: `python -m agentlab.cli demo spec-driven`

## 15. Graph and loop engineering

`GraphWorkflow` executes a directed graph whose nodes transform shared state and whose edges have guards. Cycles are permitted, but execution has a hard step cap and optional stop condition. Real workflows should make loop progress observable and test for non-termination, duplicate side effects, and state corruption on resume.

Run: `python -m agentlab.cli demo graph-loops`

## 16. Self-improving memory and distillation

`distill_repeated_patterns` promotes only repeated episodic records into candidate semantic facts and carries source record IDs as provenance. Every result is marked for human review. This conservative approach prevents a single mistaken episode from silently becoming durable policy. Production memory updates should include contradiction detection, decay, correction flows, tenant boundaries, confidence calibration, and explicit deletion propagation.

Run: `python -m agentlab.cli demo memory-distillation`

## 17. Long-horizon reliability

`reliability.py` provides retry, circuit breaker, idempotency ledger, and checkpoint primitives. The demo shows recovery after transient failures and prevents duplicate execution under a repeated idempotency key. In distributed systems the ledger/checkpoint must itself be durable and atomic with external side effects; this in-memory primitive is for learning only.

Run: `python -m agentlab.cli demo long-horizon-reliability`

## 18. Context engineering and compaction

`ContextManager` prioritizes context items under an estimated token budget, preserves protected constraints, and reports omissions. It refuses to drop protected items silently when they cannot fit. Production context management needs model-specific tokenizers, cache-aware prompt layout, retrieval provenance, recency/importance policies, and tests for semantic information loss.

Run: `python -m agentlab.cli demo context-compaction`

## 19. Model and token routing

`ModelRouter` filters providers by required capability and context window, enforces an estimated cost ceiling, then selects the cheapest compatible route with latency as a tie-breaker. The sample profiles use illustrative prices; replace them with current account-specific pricing and measured latency before making deployment decisions. Token estimation in the default runtime is approximate and not a model tokenizer.

Run: `python -m agentlab.cli demo model-routing`
