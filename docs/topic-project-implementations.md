# Independent topic projects: end-to-end implementation guide

Each project is independently executable through `agentlab project-lab <slug>`. The runner records the scenario contract, inputs, workflow graph, per-stage JSON, SQLite journal, JSONL trace, acceptance report, run summary and artifact manifest. All fixtures are deterministic/offline unless explicitly stated. The stage names below are the actual workflow step names, not proposed future work.

Run every topic from the repository root:

```bash
python -m agentlab project-lab all --output-dir reports/topic-projects/reference-run
```

Run one topic, for example:

```bash
python -m agentlab project-lab agent-swarms --output-dir reports/topic-projects/latest
```

The single-project command writes to `reports/topic-projects/latest/agent-swarms/`.

---

## 01. Agent swarms — `agent-swarms`

**Architecture:** planner → parallel impact, technical and communications specialists → synthesizer → independent verifier. The three specialist branches run concurrently after plan creation.

| Stage | Actual behaviour | Persisted evidence |
|---|---|---|
| `plan` | Defines objective and three independent workstreams | objective and workstream list |
| `impact` | Estimates affected users and severity | affected-user count, evidence list |
| `technical` | Produces root-cause hypothesis and checks | hypothesis, confidence, proposed checks |
| `communications` | Drafts cautious public wording | draft and prohibited overclaims |
| `synthesize` | Combines three role outputs | actions, owners, root-cause status |
| `verify` | Rejects unsupported root-cause certainty and missing specialist contributions | acceptance checks |

**Failure handling:** synthesis is blocked when a dependency fails; the verifier checks all required contributions. **Metrics:** specialist completion, confidence, owner coverage and guardrail pass. **Production gap:** the demo uses deterministic specialist functions, not separately trained LLM agents; add agent-specific budgets, message contracts, conflict resolution and benchmarked delegation before claiming model-based swarm capability.

**Code:** `topic_projects/agent_swarms.py`, `orchestration.py`, `engine/workflow.py`. **Tests:** `test_topic_labs.py`, `test_engine_workflow_runtime.py`.

## 02. Persistent agents — `persistent-agents`

**Architecture:** episodic writes → close/reopen SQLite store → cross-session repeated-pattern analysis → reviewed distillation gate.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `write_episodes` | Persists facts to two session IDs with provenance metadata | three records, database path |
| `recover` | Reopens storage and enumerates cross-session records | recovered count and session IDs |
| `distill` | Finds repeated facts across explicitly selected sessions | candidate text, provenance IDs, confidence and review requirement |
| `verify` | Checks restart recovery, session scope and mandatory human review | acceptance result |

**Failure handling:** missing durable records or absent review requirements fails acceptance. **Metrics:** recovery count, cross-session candidate count, provenance completeness. **Production gap:** add tenant isolation, encryption, retention/deletion, conflict resolution, access controls and concurrent-write load tests.

**Code:** `topic_projects/persistent_agents.py`, `memory.py`, `distillation.py`. **Tests:** `test_memory_reliability.py`, `test_memory_orchestration.py`.

## 03. Formal verification — `formal-verification`

**Architecture:** define a finite transition system → exhaustively explore reachable states → verify an invariant → run a deliberately unsafe transition policy → capture its counterexample.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `model` | Models approval state, execution and completion transitions | safe-model report, unsafe-model report, visited states, counterexample |
| `verify` | Requires safe model to hold and unsafe bypass to be detected | acceptance result |

**Failure handling:** a counterexample is preserved rather than suppressed. **Metrics:** states visited, invariant results, counterexample length. TLA+ model artifacts also exist under `formal/`; static artifact validation does not mean TLC has executed. **Production gap:** install TLC/Apalache in CI, model fairness/failure assumptions, refine the abstraction against implementation contracts and review state-space bounds.

**Code:** `topic_projects/formal_verification.py`, `verification.py`, `formal/`. **Tests:** `test_verification_edges.py`, `test_research_artifacts.py`.

## 04. Graders and meta-verification — `graders-meta-verification`

**Architecture:** load labelled answers → run a rule grader → compute confusion matrix/precision/recall → inspect error slices → make a release decision.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `calibrate` | Scores nine adversarial labelled examples | confusion matrix, scorecard, accept/reject decision |
| `slice_analysis` | Extracts false-positive and false-negative counts and precision/recall | error analysis |
| `verify` | Requires weak grader to be rejected with known false positives exposed | acceptance result |

**Failure handling:** a grader that fails calibration is rejected; calibration output itself is tested. **Metrics:** accuracy, precision, recall, confusion matrix. **Production gap:** use independently labelled holdouts, rater agreement, confidence intervals, subgroup analysis, grader drift monitoring and separate calibration/test datasets.

**Code:** `topic_projects/grader_meta.py`, `grading.py`, `data/rule-grader-calibration.jsonl`. **Tests:** `test_deep_grading_and_data_quality.py`, `test_safety_learning.py`.

## 05. Computer-use agents — `computer-use-agents`

**Architecture:** observe screen state → execute bounded structured action sequence → verify visible postcondition.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `observe` | Captures the mock desktop's initial visible state | initial observation |
| `act` | Runs the constrained report-opening agent with action and step limits | action trace, count, final observation |
| `verify` | Checks intended report status and action-count bound | acceptance result |

**Failure handling:** action/step limits and explicit final-state verification. **Metrics:** action count, step count, postcondition pass. **Production gap:** isolated browser/VM, domain and action allowlists, origin approvals, screenshot privacy handling, user takeover, cancellation and post-action state validation are required. This project is a mock desktop, not live desktop automation.

**Code:** `topic_projects/cua.py`, `cua.py`. **Tests:** `test_runtime_sandbox_cua.py`.

## 06. Cross-session and A2A coordination — `cross-session-a2a`

**Architecture:** capability discovery → create typed task/context → execute and produce artifact → reopen persistence → verify task lifecycle and idempotent message delivery.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `discover` | Selects specialist using capability descriptors | agent card / selected agent |
| `execute_task` | Creates task and context IDs and advances lifecycle | task state, messages, artifact record |
| `recover_and_deliver` | Reopens local store and delivers durable queue message | recovered task/artifact, delivery result |
| `verify` | Checks terminal state, artifact presence and duplicate handling | acceptance result |

**Failure handling:** invalid transitions, duplicate IDs with conflicting content and message redelivery are rejected or reconciled. **Metrics:** discovery match, lifecycle state, artifact count and delivery count. **Production gap:** this is a local A2A-inspired adapter; official protocol bindings, authentication, streaming, push notifications, remote agent trust and interoperability tests remain needed.

**Code:** `topic_projects/a2a_coordination.py`, `a2a.py`, `engine/registry.py`. **Tests:** `test_a2a_lifecycle.py`, `test_memory_orchestration.py`.

## 07. Agent sandboxes — `agent-sandboxes`

**Architecture:** execute safe example process and deliberate timeout case under constrained subprocess settings → verify exit, output and timeout behaviour.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `run_examples` | Exercises bounded command execution and a timeout fixture | process results, output cap/truncation data |
| `verify` | Checks expected completion and timeout containment | acceptance result |

**Failure handling:** wall-time limits, output caps, process cleanup and resource limits where supported. **Metrics:** exit status, elapsed time and output bytes. **Production gap:** this is not a hostile-code sandbox. Use a microVM or hardened container boundary with seccomp, namespaces, network egress policy, separate identities, ephemeral filesystem, secret isolation and escape tests.

**Code:** `topic_projects/sandbox.py`, `sandbox.py`, `docs/operations/sandbox-deployment.md`. **Tests:** `test_runtime_sandbox_cua.py`.

## 08. Test-time compute scaling — `test-time-compute`

**Architecture:** generate candidate solutions under a bounded search budget → score with verifier → choose a verified candidate → compare work budget and outcome.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `search` | Runs deterministic candidate search with bounded candidate count | candidates, verification scores and search trace |
| `verify` | Checks budget compliance and selected answer correctness | acceptance result |

**Failure handling:** finite candidate/token budget and explicit verifier. **Metrics:** candidates evaluated, verified fraction, search steps. **Production gap:** calibrate verifier precision/recall, compare pass@k and cost/latency frontiers against a single-sample baseline, and test verifier exploitation.

**Code:** `topic_projects/test_time_compute.py`, `scaling.py`. **Tests:** `test_benchmark_learning.py`.

## 09. Agent evaluations and trajectory grading — `agent-evals-trajectories`

**Architecture:** execute benchmark items → record structured trajectory → grade policy/outcome properties → verify benchmark accounting.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `benchmark` | Scores fixed deterministic task cases | task-level outcomes and aggregate score |
| `trajectory` | Builds an event trajectory for a representative run | ordered action and observation events |
| `verify` | Checks benchmark coverage and trajectory audit | acceptance result |

**Failure handling:** unsafe or malformed trajectories fail audit. **Metrics:** success rate, policy violation rate, missing evidence, task coverage. **Production gap:** add representative task sets, human-grounded outcome labels, test split/versioning, evaluator uncertainty and statistical power analysis.

**Code:** `topic_projects/agent_evaluations.py`, `evaluation.py`, `trajectory_audit.py`. **Tests:** `test_environment_evaluation.py`, `test_trajectory_audit.py`.

## 10. RLVR, GRPO and process reward models — `rlvr-grpo-prm`

**Architecture:** create synthetic rollout groups → calculate verifiable rewards and group-relative advantages → inspect process-level reward signals → verify update direction and constraints.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `train` | Demonstrates synthetic GRPO-style group scoring/update mechanics | rollout rewards, advantage values, parameter update summary |
| `process_reward` | Scores intermediate steps and compares correct/incorrect trajectories | process scores and ranking |
| `verify` | Checks expected preference direction and numeric finiteness | acceptance result |

**Failure handling:** finite-value checks and constrained synthetic updates. **Metrics:** group reward, normalized advantage and process-step ranking. **Production gap:** not neural training. A real project must add model checkpoints, real token-level log probabilities, reward model labels, KL/reference policy, distributed rollouts, reproducibility, GPU resource accounting and reward-hacking analysis.

**Code:** `topic_projects/rlvr_grpo.py`, `learning.py`. **Tests:** `test_benchmark_learning.py`, `test_safety_learning.py`.

## 11. Continual learning — `continual-learning`

**Architecture:** baseline task stream → incremental update → replay/retention evaluation → regression gate.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `initial_learning` | Establishes initial task performance | baseline memory/score state |
| `stream_update` | Adds new synthetic examples and runs replay policy | updated state and replay counts |
| `verify` | Checks new-task improvement alongside retention constraints | acceptance result |

**Failure handling:** retention threshold prevents accepting a candidate that forgets prior examples beyond the local policy. **Metrics:** old-task retention, new-task accuracy, replay count. **Production gap:** needs real streaming datasets, privacy policy, rollback, drift detection, model/data lineage and repeated-seed significance.

**Code:** `topic_projects/continual_learning.py`, `learning.py`. **Tests:** `test_safety_learning.py`.

## 12. Software factories / dark factories — `software-factories`

**Architecture:** parse/normalize requirement → create files from a constrained specification → compile/test/inspect output → publish artifact manifest.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `specify` | Validates build objective and acceptance contract | normalized spec |
| `build_project` | Generates a small multi-file project and runs its checks | file list, test result, output hashes |
| `verify` | Enforces generated project acceptance criteria | acceptance result |

**Failure handling:** invalid specifications and failing generated code are not marked complete. **Metrics:** generated file count, test pass count, build duration. **Production gap:** add isolated builders, dependency allowlists, SBOM, code signing, reproducible builds, secret scanning, adversarial project prompts and independent review.

**Code:** `topic_projects/software_factory.py`, `factory.py`, `examples/projects/factory-counter/`. **Tests:** `test_factory_project.py`, `test_factory_graph_context.py`.

## 13. Harness engineering — `harness-engineering`

**Architecture:** construct an explicit agent policy/harness → invoke typed guarded tool → record tool decision and observations → verify denial/allow rules.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `configure` | Creates allowlist, role and risk configuration | policy summary |
| `guarded_tool` | Attempts permitted and forbidden actions with typed arguments | decisions and tool result |
| `verify` | Checks least privilege and fail-closed behaviour | acceptance result |

**Failure handling:** unknown, denied, malformed and unauthorized tool calls are blocked before handler execution. **Metrics:** allow/deny/approval counts. **Production gap:** centralized identity, tenant-specific policy, auditable policy changes, shared approval consumption and remote tool attestation.

**Code:** `topic_projects/harness_engineering.py`, `harness.py`, `tools.py`, `engine/security.py`. **Tests:** `test_tools_observability.py`, `test_engine_workflow_runtime.py`.

## 14. Spec-driven / brief engineering — `spec-driven-engineering`

**Architecture:** parse structured brief → validate requirement fields and acceptance criteria → map requirements to implementation/test evidence → fail when untraced requirements remain.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `parse_brief` | Loads and validates a machine-readable brief | normalized requirement objects |
| `traceability` | Builds requirement-to-evidence map | coverage and missing trace links |
| `verify` | Checks all required brief items are represented | acceptance result |

**Failure handling:** missing requirements or traceability gaps fail closed. **Metrics:** requirement coverage and untraced requirement count. **Production gap:** add stakeholder approval, change history, ambiguity review, versioned contracts and bidirectional code/test links.

**Code:** `topic_projects/spec_driven.py`, `specs.py`. **Tests:** `test_factory_graph_context.py`, `test_research_artifacts.py`.

## 15. Graph and loop engineering — `graph-loop-engineering`

**Architecture:** execute stateful graph nodes with conditional edges → apply repair loop → stop on accepted quality or hard step cap.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `execute_graph` | Runs inspect/repair/complete logic and loop bounds | state transition trace, repair count, stop reason |
| `verify` | Checks accepted terminal condition, repair occurred and cap respected | acceptance result |

**Failure handling:** finite step cap prevents an infinite repair loop. **Metrics:** transitions, loop count, repair count and termination reason. **Production gap:** add distributed graph scheduling, fairness, starvation checks, loop-progress guarantees and stochastic convergence evaluation.

**Code:** `topic_projects/graph_loop.py`, `graph.py`. **Tests:** `test_factory_graph_context.py`.

## 16. Self-improving memory and distillation — `self-improving-memory`

**Architecture:** collect episodic records → detect repeated pattern with source IDs → require approval → promote to semantic memory → verify provenance.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `collect` | Stores examples from three sessions and a one-off event | episode records and DB path |
| `distill` | Extracts repeated pattern with source provenance | candidate, source IDs, confidence |
| `approve` | Promotes candidate through an explicit reviewer field | semantic memory record ID |
| `verify` | Checks a semantic record exists after promotion | acceptance result |

**Failure handling:** absent candidate is not promoted; promotion requires the explicit approval stage. **Metrics:** episode count, candidate count, provenance count, promotions. **Production gap:** reviewer identity, conflict resolution, data consent/deletion, memory poisoning detection and rollback history need stronger treatment.

**Code:** `topic_projects/memory_distillation.py`, `distillation.py`, `memory.py`. **Tests:** `test_memory_reliability.py`.

## 17. Long-horizon reliability — `long-horizon-reliability`

**Architecture:** persist checkpoints → simulate transient failure and retry → persist idempotency result → re-open and replay result without re-executing.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `checkpoint` | Stores named workflow states and reloads one after reopening DB | recovered checkpoint |
| `retry_and_dedupe` | Executes transient operation with retry, then stores and replays result | attempt count and replay equality |
| `verify` | Checks checkpoint, retry and deduplication | acceptance result |

**Failure handling:** bounded retry policy and persistent idempotency ledger. **Metrics:** attempts, recovered checkpoint count and duplicate suppression. **Production gap:** crash injection around external side-effect boundaries, lease expiry/recovery, outbox patterns and operator reconciliation are required.

**Code:** `topic_projects/long_horizon.py`, `reliability.py`, `engine/journal.py`. **Tests:** `test_memory_reliability.py`, `test_engine_workflow_runtime.py`.

## 18. Context engineering and compaction — `context-engineering`

**Architecture:** assemble policy, task, evidence, history and noise items → rank and budget → retain protected items → emit omission log → verify constraints.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `assemble` | Compacts context to a finite estimated-token budget | included/omitted IDs, text and estimated tokens |
| `verify` | Ensures protected policy/task/security items remain and low-priority noise is omitted | acceptance result |

**Failure handling:** if protected items cannot fit, compaction reports an error rather than silently dropping them. **Metrics:** estimated token count, utilization, omitted item count. **Production gap:** provider tokenizers, quality retention experiments, prompt injection controls and semantic-loss evaluation.

**Code:** `topic_projects/context_engineering.py`, `context.py`. **Tests:** `test_factory_graph_context.py`.

## 19. Model and token routing — `model-token-routing`

**Architecture:** route by capabilities, cost/latency estimate and max-token budget → invoke selected provider → use budgeted circuit-breaker fallback → verify usage.

| Stage | Actual behaviour | Evidence |
|---|---|---|
| `route` | Chooses a profile satisfying required capability and budget | selected model, cost estimate, input/output token budget |
| `fallback_policy` | Invokes a fallback wrapped by budget ledger and circuit breaker | provider result and usage record |
| `verify` | Checks capability match, cost ceiling and token ceiling | acceptance result |

**Failure handling:** no eligible model or exhausted budget is an explicit error; fallback is bounded. **Metrics:** estimated cost, estimated tokens, provider selected and fallback usage. **Production gap:** provider-specific tokenizers, live price/SLA data, actual observed latency, quotas, region/data residency and billing reconciliation.

**Code:** `topic_projects/model_routing.py`, `routing.py`, `engine/providers.py`. **Tests:** `test_runtime.py`, `test_benchmark_learning.py`.

---

## Shared evidence contract

Each run writes a machine-readable workflow definition and immutable-by-convention output bundle. The SHA-256 manifest can detect artifact changes after the run, but a production supply-chain process should sign the manifest using a key outside the build worker and retain it in a separate trusted system.
