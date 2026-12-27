# Portfolio traceability matrix

Reviewed against the source tree on 2026-12-27. Each row connects the requested capability to implementation, a runnable demo, tests, documentation, and tangible evidence. The table is intended to prevent a topic from being represented by a heading alone.

| # | Capability | Primary implementation | Runnable path | Regression coverage | Documents / evidence |
|---:|---|---|---|---|---|
| 1 | Agent swarms | `src/agentlab/orchestration.py` | `python -m agentlab demo swarm` | `tests/test_memory_orchestration.py`, `tests/test_pipeline.py` | `docs/topics/01-agent-swarms.md`; invoice project specialist review |
| 2 | Persistent agents | `src/agentlab/memory.py` | `python -m agentlab demo persistent-agents` | `tests/test_memory_orchestration.py`, `tests/test_memory_reliability.py` | `docs/topics/02-persistent-agents.md`; `agent_state.sqlite3` |
| 3 | Formal verification | `src/agentlab/verification.py`, `formal/AgentQueue.tla` | `python -m agentlab demo formal-verification`; optional TLC command in formal-methods guide | `tests/test_verification_edges.py`, `tests/test_verification_grading.py`, `tests/test_research_artifacts.py` | `docs/topics/03-formal-verification.md`, `docs/formal-methods/tla-queue-model.md`; Python state exploration plus TLA+ model/config (TLC not bundled) |
| 4 | Graders and meta-verification | `src/agentlab/grading.py` | `python -m agentlab demo graders`; `python scripts/run_grader_calibration.py` | `tests/test_deep_grading_and_data_quality.py`, `tests/test_verification_grading.py`, `tests/test_research_artifacts.py` | `docs/topics/04-graders-meta-verification.md`; shared packaged adversarial fixture with 3 false positives / 9 cases, identical CLI/topic-lab results and rejected deployment decision |
| 5 | Computer-use agents | `src/agentlab/cua.py` | `python -m agentlab demo cua` | `tests/test_runtime_sandbox_cua.py` | `docs/topics/05-computer-use-agents.md`; `examples/cua/mock-page.json` |
| 6 | Cross-session / A2A coordination | `src/agentlab/a2a.py`, `src/agentlab/memory.py`, `src/agentlab/orchestration.py` | `python -m agentlab demo a2a`; `python -m agentlab topic-lab cross-session-a2a` | `tests/test_a2a_lifecycle.py`, `tests/test_memory_reliability.py`, `tests/test_memory_orchestration.py` | `docs/topics/06-cross-session-a2a.md`; local descriptor/task fixtures and schemas; persistent task/context/artifact store plus separate durable queue; explicitly not protocol conformance |
| 7 | Agent sandboxes | `src/agentlab/sandbox.py` | `python -m agentlab demo sandbox` | `tests/test_runtime_sandbox_cua.py` | `docs/topics/07-agent-sandboxes.md`; timeout, bounded-output and resource-limit results |
| 8 | Test-time compute scaling | `src/agentlab/scaling.py` | `python -m agentlab demo test-time-scaling` | `tests/test_benchmark_learning.py` | `docs/topics/08-test-time-compute.md`; best-of-N, self-consistency, adaptive stopping and bounded beam-search outputs |
| 9 | Agent evals / trajectory grading | `src/agentlab/evaluation.py` (`EvaluationSuite`, `EnvironmentEvaluationSuite`), `src/agentlab/benchmark.py` (`BenchmarkRunner`, `pass_at_k`), `src/agentlab/trajectory_audit.py` | `python -m agentlab demo trajectory-grading`; `python scripts/run_environment_evaluation.py`; `python -m agentlab audit-trajectory ...` | `tests/test_environment_evaluation.py`, `tests/test_benchmark_learning.py`, `tests/test_trajectory_audit.py` | `docs/topics/09-agent-evals-trajectories.md`; `examples/evaluations/environment-cases.jsonl`; `reports/environment-evaluation/reference-run.json`; `reports/trajectory_audit_fixtures.json` |
| 10 | RLVR / GRPO / PRM | `src/agentlab/learning.py` | `python -m agentlab demo grpo` | `tests/test_benchmark_learning.py`, `tests/test_safety_learning.py` | `docs/topics/10-rlvr-grpo-prm.md`; synthetic `training_log` and PRM audit |
| 11 | Continual learning | `src/agentlab/learning.py` | `python -m agentlab demo continual-learning` | `tests/test_safety_learning.py` | `docs/topics/11-continual-learning.md`; replay-buffer sample |
| 12 | Software factories / dark factories | `src/agentlab/factory.py`, `src/agentlab/pipeline.py` | `python examples/run_factory_project.py` | `tests/test_factory_project.py`, `tests/test_pipeline.py` | `docs/topics/12-software-factories.md`; `reports/factory_counter/latest/` |
| 13 | Harness engineering | `src/agentlab/harness.py`, `src/agentlab/tools.py`, `src/agentlab/observability.py` | `python -m agentlab demo harness` | `tests/test_tools_observability.py`, `tests/test_runtime.py` | `docs/topics/13-harness-engineering.md`; trace and artifact manifests |
| 14 | Spec / brief-driven engineering | `src/agentlab/specs.py`, `src/agentlab/factory.py` | `python -m agentlab demo spec-driven` | `tests/test_factory_project.py`, `tests/test_factory_graph_context.py` | `docs/topics/14-spec-driven-engineering.md`; `schemas/project-brief.schema.json` |
| 15 | Graph and loop engineering | `src/agentlab/graph.py` | `python -m agentlab demo graph-loops` | `tests/test_factory_graph_context.py` | `docs/topics/15-graph-loop-engineering.md`; bounded transition trace |
| 16 | Self-improving memory / distillation | `src/agentlab/distillation.py`, `src/agentlab/memory.py` | `python -m agentlab demo memory-distillation` | `tests/test_safety_learning.py` | `docs/topics/16-memory-distillation.md`; source-linked memory candidates |
| 17 | Long-horizon reliability | `src/agentlab/reliability.py`, `src/agentlab/memory.py` | `python -m agentlab demo long-horizon-reliability` | `tests/test_memory_reliability.py` | `docs/topics/17-long-horizon-reliability.md`; checkpoint, retry, lease and idempotency tests |
| 18 | Context engineering / compaction | `src/agentlab/context.py` | `python -m agentlab demo context-compaction` | `tests/test_factory_graph_context.py` | `docs/topics/18-context-engineering.md`; `examples/context/context-items.json` |
| 19 | Model / token routing | `src/agentlab/routing.py`, `src/agentlab/runtime.py` | `python -m agentlab demo model-routing` | `tests/test_runtime.py` | `docs/topics/19-model-token-routing.md`; route decision and budget details |

## Evidence levels

- **Unit test:** checks one deterministic contract and its failure boundaries.
- **Integration test:** checks multiple modules collaborating inside one process or SQLite store.
- **End-to-end fixture:** executes from checked-in input and brief to generated artifacts.
- **Reference report:** records the exact local result at the time of generation. It is not a generalization claim or an independent benchmark leaderboard.
- **External provider check:** requires a reachable provider endpoint and valid credentials. No such live provider result is included in the offline reference run.

## Reproduction commands

```bash
python -W error::ResourceWarning -m unittest discover -s tests -v
python -m compileall -q src tests examples scripts
python -m agentlab demo all --output reports/latest_demo_results.json
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
python scripts/verify_topic_lab_artifacts.py reports/topic-labs/latest
python scripts/run_grader_calibration.py
python scripts/run_environment_evaluation.py
python scripts/validate_topic_lab_schemas.py
python scripts/check_formal_model_contract.py
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/latest
python examples/run_factory_project.py
python scripts/verify_trajectory_fixtures.py
python scripts/check_secrets.py
python scripts/verify_artifacts.py reports/end_to_end/reference_run
```

## Adding or changing a topic

A contribution is incomplete until it has a source module, a documented interface, deterministic sample input, expected outcome, positive and negative tests, a runnable entry point, a topic page, a limitations statement, and an updated traceability row. Changes to the output contract must update JSON Schemas and checked-in reference reports. Never update expected outcomes only to make a failing implementation pass; record why the underlying contract changed.


## v0.8 modular project architecture

| Layer | Implementation | Contract / evidence |
|---|---|---|
| Reusable workflow runtime | `src/agentlab/engine/` | DAG validation, bounded parallelism, retries, run-scoped result replay, journal hash chain, compensation; `tests/test_engine_workflow_runtime.py` |
| Independent topic products | `src/agentlab/topic_projects/` | 19 project workflows with step artifacts; `tests/test_topic_projects.py`; `reports/topic-projects/v0.8.0-reference/` |
| Support desk application | `src/agentlab/use_cases/support_desk.py` | Ticket state machine, PII treatment, local BM25 retrieval, citations, review routing; `tests/test_use_case_applications.py` |
| Incident operations application | `src/agentlab/use_cases/incident_operations.py` | Read-only diagnosis, dry-run defaults, signed argument-bound operator grants; `tests/test_use_case_applications.py` |
| Local control plane | `src/agentlab/control_plane/app.py` | Bearer auth, rate limiting, schema validation, run index and trace retrieval; `tests/test_control_plane.py` |
| Provider resilience | `src/agentlab/engine/providers.py` | Circuit breaker, ordered fallback, usage budget accounting |
| Capability registry | `src/agentlab/engine/registry.py` | F1 capability ranking and bounded local concurrency leases |

Run the independent projects with `python -m agentlab project-lab all --output-dir reports/topic-projects/latest`; inspect the detailed [19-topic stage guide](topic-project-implementations.md). Run vertical projects with `python -m agentlab use-case support-desk` or `python -m agentlab use-case incident-operations`. The development API is covered by [control-plane documentation](control-plane.md).

## v0.8 application and telemetry expansion

| Project capability | Implementation | Evidence |
|---|---|---|
| Evaluation workbench | `src/agentlab/evaluation_workbench/` (`models.py`, `policy.py`, `graders.py`, `application.py`); compatibility facade in `use_cases/` | `tests/test_evaluation_workbench.py`; `reports/use-cases/v0.8.0-evaluation-workbench/` |
| Workflow telemetry | `src/agentlab/engine/telemetry.py`; `WorkflowEngine._record` | `tests/test_engine_workflow_runtime.py`; `reports/telemetry/v0.8.0-reference/` JSONL and failure report |
| Support policy enforcement | `SupportPolicy`, `SupportDeskApplication` | PII redaction tests, strict policy schema and customer-event export checks |
| Incident policy enforcement | `IncidentPolicy`, `IncidentOperationsApplication` | threshold, service allowlist, maximum replicas and approval-bound action tests |
