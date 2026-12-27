# Research-to-implementation playbook

This document records how the research catalogue is translated into an engineering sequence. It prevents the repository from treating a paper citation as proof that a feature has been reproduced.

## Maturity ladder

| Level | Meaning | Evidence required |
|---|---|---|
| L0 — Concept | A written design or linked reference | Scope, assumptions and known gaps |
| L1 — Deterministic baseline | A local implementation with fixed fixtures | Unit tests, explicit result and deterministic output |
| L2 — Operational prototype | Persistence, retries, budgets, traces and negative tests | Restart tests, failure injection, audit trail and runbooks |
| L3 — Provider-integrated | External model/tool or infrastructure integration | Pinned versions, credentials by environment, provider contract tests and cost/latency evidence |
| L4 — Research reproduction | A paper/benchmark method is reproduced | Exact method, data/model/commit versions, compute budget, seeds, baseline comparison and statistical reporting |
| L5 — Production service | Operated under real trust, availability and compliance constraints | Threat model, SLOs, monitoring, incident handling, red-team results and controlled rollout |

A project can have different maturity levels for different subsystems. For example, the local queue can be an L2 operational prototype while protocol interoperability remains L0/L1.

## Topic-specific design decisions

| Topic | Research-derived design decision | Evidence that must not be skipped |
|---|---|---|
| Agent swarms | Start with a single agent or workflow; add bounded specialist fan-out only when tasks are separable. | Compare quality, latency, cost and failure rate against a single-agent baseline. |
| Persistent agents | Separate thread checkpointing, episodic history, semantic memory and curated knowledge. | Restart/reopen tests, provenance, conflict resolution, deletion and scoped retrieval tests. |
| Formal verification | Specify state, actions, invariants and assumptions before implementing concurrency-sensitive behavior. | Model-check finite bounds; preserve counterexamples; test the implementation against a reviewed refinement map. |
| Graders | Use executable assertions for exact facts; use rubric or model graders only for genuinely semantic dimensions. | Human-labelled held-out set, confusion matrix, calibration drift, adversarial negation/paraphrase cases. |
| CUA | Make each action typed, scoped, observable, reversible where possible and approval-bound. | Screenshot/action traces, stale-screen checks, exact-argument approval binding and safe recovery. |
| A2A | Separate discovery, message content, task lifecycle, context correlation, artifacts and transport security. | Versioned schema tests, auth tests, interoperability suite, idempotent side effects and duplicate delivery tests. |
| Sandboxes | Treat generated code and tool outputs as hostile. | Escape tests, network/credential isolation, quotas, kernel/VM boundary review and teardown verification. |
| Test-time compute | Treat search as a measurable allocation problem, not a free quality multiplier. | Quality-vs-budget curve, verifier calibration, repeated seeds and compute accounting. |
| Agent evals | Measure end state and trajectory, not only final text. | Versioned tasks, environment state assertions, category breakdown and reproducible benchmark harness. |
| RLVR/GRPO/PRM | Validate reward verifiers before training; monitor reward hacking and data leakage. | Reference policy, group sampling, normalization/clipping choices, KL, reward/length distributions, held-out verifier audits. |
| Continual learning | Separate durable user memory from model parameter updates; maintain rehearsal and rollback. | Forward/backward transfer, catastrophic forgetting, retention, privacy and consent checks. |
| Software factories | Generate repository changes through staged, gated workflows. | Build/test/lint/security/license checks, isolated execution, provenance and human promotion gate. |
| Harness engineering | Make repository state, tool policy, budget, traces and feedback loops legible to the agent and reviewer. | Contract tests, trace completeness, tool-failure injection and repository health gates. |
| Spec-driven engineering | Convert intent into testable acceptance criteria before implementation. | Traceability from requirement to test to artifact; ambiguity and change-control logs. |
| Graph/loop engineering | Make state transitions explicit; bound cycles and define terminal states. | Reachability, loop bounds, cancellation, resume and property tests. |
| Memory distillation | Extract candidate facts, not automatic truth; keep source/time/scope and review lifecycle. | Conflict tests, source provenance, temporal updates, deletion propagation and retrieval evaluation. |
| Long-horizon reliability | Use checkpoints, idempotency, retry classes, deadlines and operator-owned recovery. | Crash injection around side effects, duplicate delivery, recovery drills and SLO measurement. |
| Context engineering | Preserve policy, current state, evidence and uncertainty under explicit budgets. | Tokenizer-aware accounting, golden compaction tests, citation retention and stale-memory handling. |
| Routing | Route by constraints first, then optimize quality/cost/latency. | Live price/usage reconciliation, provider fallback drills, quotas, regional constraints and fairness. |

## Minimum evidence bundle for every topic

Every topic lab should produce or point to:

1. A scenario contract with inputs, assumptions, scope and acceptance conditions.
2. A workflow diagram and ordered explanation of the end-to-end lifecycle.
3. Source modules and focused regression tests.
4. At least one positive and one negative/failure case where applicable.
5. Machine-readable result and acceptance report.
6. An ordered trace with run identity and timestamps.
7. Metrics with denominators and documented interpretation.
8. Artifact hashes and environment/version metadata when external components are involved.
9. A clear evidence boundary and production-hardening checklist.

## Why some integrations remain optional

External model providers, model weights, sandboxes, A2A registries, browsers and GPU-based training environments have costs, account dependencies and changing contracts. The offline baseline is designed to be clone-and-run. Provider-specific implementations belong behind adapters and must be verified in the environment where the credentials and infrastructure are configured.
