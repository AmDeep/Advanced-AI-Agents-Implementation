# Topic deep dives

Each page explains the problem, the implementation, how to run it, the evidence it emits, the failure modes covered by tests, the current boundary, and practical next steps. These are reference architectures intended for review and adaptation, not blanket production certifications.

| Topic | Page | Implementation | Demo |
|---|---|---|---|
| Agent swarms | [01-agent-swarms.md](01-agent-swarms.md) | `orchestration.py` | `swarm` |
| Persistent agents | [02-persistent-agents.md](02-persistent-agents.md) | `memory.py` | `persistent-agents` |
| Formal verification | [03-formal-verification.md](03-formal-verification.md) | `verification.py` | `formal-verification` |
| Graders and meta-verification | [04-graders-meta-verification.md](04-graders-meta-verification.md) | `grading.py` | `graders` |
| Computer-use agents | [05-computer-use-agents.md](05-computer-use-agents.md) | `cua.py` | `cua` |
| Cross-session and A2A | [06-cross-session-a2a.md](06-cross-session-a2a.md) | `a2a.py`, `memory.py`, `orchestration.py` | `a2a` |
| Agent sandboxes | [07-agent-sandboxes.md](07-agent-sandboxes.md) | `sandbox.py` | `sandbox` |
| Test-time compute scaling | [08-test-time-compute.md](08-test-time-compute.md) | `scaling.py` | `test-time-scaling` |
| Agent evaluations and trajectory grading | [09-agent-evals-trajectories.md](09-agent-evals-trajectories.md) | `evaluation.py`, `benchmark.py`, `grading.py` | `trajectory-grading` |
| RLVR, GRPO, PRM | [10-rlvr-grpo-prm.md](10-rlvr-grpo-prm.md) | `learning.py` | `grpo` |
| Continual learning | [11-continual-learning.md](11-continual-learning.md) | `learning.py` | `continual-learning` |
| Software factories | [12-software-factories.md](12-software-factories.md) | `factory.py`, `pipeline.py` | `software-factory`, workflow |
| Harness engineering | [13-harness-engineering.md](13-harness-engineering.md) | `harness.py`, `tools.py`, `observability.py` | `harness` |
| Spec / brief engineering | [14-spec-driven-engineering.md](14-spec-driven-engineering.md) | `specs.py`, `factory.py` | `spec-driven` |
| Graph and loop engineering | [15-graph-loop-engineering.md](15-graph-loop-engineering.md) | `graph.py` | `graph-loops` |
| Self-improving memory | [16-memory-distillation.md](16-memory-distillation.md) | `memory.py`, `distillation.py` | `memory-distillation` |
| Long-horizon reliability | [17-long-horizon-reliability.md](17-long-horizon-reliability.md) | `reliability.py`, `memory.py` | `long-horizon-reliability` |
| Context engineering | [18-context-engineering.md](18-context-engineering.md) | `context.py` | `context-compaction` |
| Model and token routing | [19-model-token-routing.md](19-model-token-routing.md) | `routing.py`, `runtime.py` | `model-routing` |

## Cross-cutting engineering material

- [Architecture](../architecture.md)
- [Evaluation methodology](../evaluation-methodology.md)
- [Security threat model](../security-threat-model.md)
- [TLA+ queue model](../formal-methods/tla-queue-model.md)
- [TLA+ task lifecycle model](../formal-methods/tla-task-lifecycle-model.md)
- [Known limitations and non-goals](../known-limitations.md)
- [Research matrix](../research/research-matrix.md)
- [Operations runbook](../operations/runbook.md)

## Executable project workflows

The 19 topic pages have corresponding independently runnable project workflows, with concrete stage names, inputs, outputs, acceptance checks and production gaps documented in the [topic project implementation guide](../topic-project-implementations.md). Run all of them using `python -m agentlab project-lab all --output-dir reports/topic-projects/reference-run`.
