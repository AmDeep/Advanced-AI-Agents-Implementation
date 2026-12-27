# Production-readiness matrix

This portfolio is an engineering reference, not a certification. The table is deliberately conservative.

| Capability | Local reference status | Production gap / required work |
|---|---|---|
| Swarm orchestration | Deterministic specialists, parallel stages, synthesis | Dynamic scheduling, quotas, cancellation, distributed tracing, adversarial coordination tests |
| Persistent agents | Local SQLite memory/checkpoint examples | Tenant partitioning, encryption, retention, migrations, concurrent writers, data deletion workflows |
| Formal verification | Python state exploration and TLA+ model artifacts | Execute TLC/Apalache in CI, refine assumptions, inspect counterexamples, connect model to implementation contracts |
| Graders | Rule-based scoring and held-out calibration fixture | Human labels, inter-rater agreement, calibration drift, adversarial test sets, grader versioning |
| CUA | Mock observe-act-verify loop | Isolated browser/desktop, domain/action allowlists, consent, origin approval, secure screenshots, cancellation |
| A2A | SQLite-backed local task/message adapter | Official wire protocol interoperability, agent-card hosting, auth, streaming, push notification, remote trust |
| Sandboxes | Best-effort subprocess limits | Dedicated microVM/container runtime, seccomp, namespaces, egress proxy, credential isolation, escape testing |
| Test-time compute | Deterministic candidate search and verification | Real model calls, cost/latency frontier, calibrated verifiers, benchmark contamination controls |
| Agent evaluation | Synthetic datasets and trajectory auditing | Representative task corpus, human-grounded outcomes, statistical power, external replication |
| RLVR / GRPO / PRM | Synthetic math mechanics | Trainable model, reward quality, distributed rollout, KL controls, reproducible GPU runs, reward hacking studies |
| Continual learning | Synthetic replay/retention exercise | Real task stream, catastrophic forgetting studies, privacy/consent, rollback, model/data lineage |
| Software factories | Local spec-to-project build and test gates | Hostile repository testing, signed provenance, dependency/SBOM policy, independent review, isolated CI |
| Harness engineering | Typed tools, fail-closed policy, event logs | Central policy service, distributed identity, tool attestations, audit retention, service-level objectives |
| Spec-driven engineering | JSON briefs and traceability artifacts | Stakeholder approval, change control, ambiguity handling, contract evolution |
| Graph / loop engineering | Local graph executor and cycle checks | Streaming state, distributed scheduler, fairness, starvation and oscillation evaluation |
| Memory distillation | Candidate generation and review gate | Provenance, user consent, deletion, conflict resolution, drift measurement, memory poisoning defenses |
| Long-horizon reliability | Checkpoints, retry, dedupe and compensation | Crash/fault injection at scale, durable external workflow platform, operator recovery and replay drills |
| Context engineering | Evidence-aware compaction prototype | Real tokenizers/providers, retrieval quality tests, loss audits, prompt injection and context poisoning tests |
| Model/token routing | Local routing and budget ledger | Live cost data, provider SLA measurements, region/data constraints, billing reconciliation, fallback tests |

## Release gate

Never change a row to production-ready on the basis of unit tests alone. Require threat-model review, independent acceptance tests, failure injection, live dependency contract tests, observability, security review, data-protection review, operational ownership and a rollback plan.
