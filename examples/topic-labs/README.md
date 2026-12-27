# Topic labs

Each of the 19 portfolio topics has a machine-readable scenario, an end-to-end workflow guide, a mapped implementation, test anchors, acceptance criteria, and a deterministic offline execution command.

| Topic | Lab | Implementation | Regression tests |
|---|---|---|---|
| T01 Agent swarms and delegation | [`01-agent-swarms/`](./01-agent-swarms/README.md) | `src/agentlab/orchestration.py` | `tests/test_memory_orchestration.py` |
| T02 Persistent agents and cross-session memory | [`02-persistent-agents/`](./02-persistent-agents/README.md) | `src/agentlab/memory.py` | `tests/test_memory_orchestration.py`, `tests/test_memory_reliability.py` |
| T03 Formal verification of agent workflows | [`03-formal-verification/`](./03-formal-verification/README.md) | `src/agentlab/verification.py`, `formal/AgentQueue.tla` | `tests/test_verification_edges.py`, `tests/test_verification_grading.py` |
| T04 Graders and meta-verification | [`04-graders-meta-verification/`](./04-graders-meta-verification/README.md) | `src/agentlab/grading.py` and packaged calibration fixtures | `tests/test_deep_grading_and_data_quality.py`, `tests/test_verification_grading.py`, `tests/test_research_artifacts.py` |
| T05 Computer-use agents (CUA) | [`05-computer-use-agents/`](./05-computer-use-agents/README.md) | `src/agentlab/cua.py` | `tests/test_runtime_sandbox_cua.py` |
| T06 Cross-session coordination and A2A | [`06-cross-session-a2a/`](./06-cross-session-a2a/README.md) | `src/agentlab/a2a.py`, `src/agentlab/memory.py`, `src/agentlab/orchestration.py` | `tests/test_a2a_lifecycle.py`, `tests/test_memory_reliability.py`, `tests/test_memory_orchestration.py` |
| T07 Agent execution sandboxes | [`07-agent-sandboxes/`](./07-agent-sandboxes/README.md) | `src/agentlab/sandbox.py` | `tests/test_runtime_sandbox_cua.py` |
| T08 Test-time compute scaling | [`08-test-time-compute/`](./08-test-time-compute/README.md) | `src/agentlab/scaling.py` | `tests/test_benchmark_learning.py` |
| T09 Agent evaluation and trajectory grading | [`09-agent-evals-trajectories/`](./09-agent-evals-trajectories/README.md) | `src/agentlab/evaluation.py`, `src/agentlab/benchmark.py`, `src/agentlab/trajectory_audit.py` | `tests/test_environment_evaluation.py`, `tests/test_benchmark_learning.py`, `tests/test_trajectory_audit.py` |
| T10 RLVR, GRPO and process reward models | [`10-rlvr-grpo-prm/`](./10-rlvr-grpo-prm/README.md) | `src/agentlab/learning.py` | `tests/test_benchmark_learning.py`, `tests/test_safety_learning.py` |
| T11 Continual learning for agents | [`11-continual-learning/`](./11-continual-learning/README.md) | `src/agentlab/learning.py` | `tests/test_safety_learning.py` |
| T12 Software factories and dark factories | [`12-software-factories/`](./12-software-factories/README.md) | `src/agentlab/factory.py`, `src/agentlab/pipeline.py` | `tests/test_factory_project.py`, `tests/test_pipeline.py` |
| T13 Harness engineering | [`13-harness-engineering/`](./13-harness-engineering/README.md) | `src/agentlab/harness.py`, `src/agentlab/tools.py`, `src/agentlab/observability.py` | `tests/test_tools_observability.py` |
| T14 Spec-driven and brief engineering | [`14-spec-driven-engineering/`](./14-spec-driven-engineering/README.md) | `src/agentlab/specs.py`, `src/agentlab/factory.py` | `tests/test_factory_graph_context.py`, `tests/test_factory_project.py` |
| T15 Graph and loop engineering | [`15-graph-loop-engineering/`](./15-graph-loop-engineering/README.md) | `src/agentlab/graph.py` | `tests/test_factory_graph_context.py` |
| T16 Self-improving memory and distillation | [`16-self-improving-memory/`](./16-self-improving-memory/README.md) | `src/agentlab/distillation.py`, `src/agentlab/memory.py` | `tests/test_memory_reliability.py` |
| T17 Long-horizon reliability | [`17-long-horizon-reliability/`](./17-long-horizon-reliability/README.md) | `src/agentlab/reliability.py`, `src/agentlab/memory.py` | `tests/test_memory_reliability.py` |
| T18 Context engineering and compaction | [`18-context-engineering/`](./18-context-engineering/README.md) | `src/agentlab/context.py` | `tests/test_factory_graph_context.py` |
| T19 Model and token routing | [`19-model-token-routing/`](./19-model-token-routing/README.md) | `src/agentlab/routing.py`, `src/agentlab/runtime.py` | `tests/test_runtime.py` |

## Run all 19 workflows

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

The command writes a suite index and an artifact bundle for each topic. Each bundle includes the source scenario, workflow contract, raw result, evaluated acceptance checks, lifecycle trace, metrics, Python/platform runtime metadata and SHA-256 manifest. The lifecycle trace includes an explicit `workflow_contract_recorded` event before the implementation event. Each lab currently executes its mapped deterministic reference demo as one operation; the ordered prose steps are the documented system workflow, not a claim that the runtime schedules every step as an independent node. The checked-in `reports/topic-labs/reference-run/` folder is a deterministic reference run; runtime milliseconds and run IDs naturally vary when rerun.

## Research

Use [`docs/research/source-catalog.md`](../../docs/research/source-catalog.md) as the curated research entry point and [`docs/portfolio-traceability.md`](../../docs/portfolio-traceability.md) for the complete code/test/document/evidence matrix.
