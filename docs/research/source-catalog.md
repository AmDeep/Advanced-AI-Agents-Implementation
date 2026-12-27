# Research and implementation source catalog

**Reviewed:** 2026-12-27. This is a curated engineering reading list, not a claim that the portfolio reproduces every cited system or paper. Prefer the linked primary specification, paper, or maintainer documentation over secondary summaries. Re-check versions before adopting external APIs.

## How to use this catalog

For each topic, the source should influence one or more of: the architecture, the test strategy, the operational controls, or the evaluation design. The `What we borrow` and `What we do not claim` notes are deliberate. Similar terminology does not imply protocol compatibility or equivalent research results.

## 1. Agent swarms and delegation

- [OpenAI Agents SDK — multi-agent orchestration](https://openai.github.io/openai-agents-python/multi_agent/) explains manager-style `agents as tools`, handoffs, parallelism, chaining and evaluator loops.
- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview) models a workflow as state, nodes and edges, mixing deterministic and model-driven steps.
- [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents) emphasizes simple composable patterns, well-designed tools, and the cost/error-compounding trade-offs of autonomy.

**Applied here:** task contracts, specialized roles, bounded fan-out, deterministic task ordering, explicit partial failures, and a graph/loop alternative. The local swarm is not a distributed scheduler and does not imply that more agents are better.

## 2. Persistent agents and memory

- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) separates thread-scoped checkpoints from cross-thread long-term stores.
- [Letta memory and dreaming](https://docs.letta.com/configuration/memory) describes inspectable memory files, explicit teaching, reviewable updates and consolidation.
- [MemGPT paper](https://arxiv.org/abs/2310.08560) proposes virtual context management with multiple memory tiers and interrupts.

**Applied here:** session-scoped episodic storage, explicit provenance and reviewed semantic promotion. A conversation transcript, workflow checkpoint, episodic memory and semantic fact are different data products and should not be collapsed into one table or prompt.

## 3. Formal verification

- [TLA+](https://lamport.azurewebsites.net/tla/tla.html) is the specification language for describing concurrent and distributed systems.
- [TLA+ Examples](https://github.com/tlaplus/Examples) contains reusable specifications and models checked with TLC, Apalache or TLAPS.
- [Apalache documentation](https://apalache-mc.org/docs/apalache/index.html) describes symbolic bounded model checking for TLA+.
- [Agentic Model Checking (2026)](https://arxiv.org/abs/2605.21434) explores a pattern where agents propose specifications/refinements while a bounded model checker validates soundness-relevant decisions.

**Applied here:** a finite transition-system checker, safety invariants and counterexample fixtures. This is not a TLA+ parser, SMT backend, proof assistant or proof of arbitrary Python/model correctness. A production extension should emit TLA+ and invoke TLC/Apalache in CI.

## 4. Graders and meta-verification

- [OpenAI grader guide](https://developers.openai.com/api/docs/guides/graders) documents rubric-style string, similarity, model and Python graders. **Lifecycle note:** the page reports that Hosted Evals shut down on 2026-11-30 and legacy grader endpoints shut down on 2026-12-15; treat it as a design/reference guide, not a currently available hosted endpoint.
- [Inspect AI](https://inspect.aisi.org.uk/) provides composable datasets, solvers, tools and scorers for evaluations.
- [Promptfoo assertions and metrics](https://www.promptfoo.dev/docs/configuration/expected-outputs/) supports checks against expected values and conditions, including structured and custom assertions.

**Applied here:** executable checks first, then a separate grader-calibration audit with confusion matrix, precision, recall, specificity and F1. The toy keyword grader is not a semantic judge; its nine labelled calibration cases intentionally expose three false positives and cause a reject decision. This is a useful regression signal, not a statistically sufficient deployment guarantee.

## 5. Computer-use agents (CUA)

- [OpenAI computer-use guide](https://developers.openai.com/api/docs/guides/tools-computer-use) describes the interaction loop and makes the application responsible for the driver, session, permissions and cleanup.
- [Anthropic computer-use tool guide](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool) describes screenshot, mouse and keyboard operations and warns about dedicated VMs/containers, minimal privileges and network allowlists.
- [OSWorld paper](https://arxiv.org/abs/2404.07972) evaluates multimodal agents in real computer environments with execution-based task evaluation.

**Applied here:** observe → plan → validate → act → observe → verify, action schema validation, idempotency identifiers, budgets and explicit mock-only boundary. The mock desktop is not OSWorld and does not automate a real browser or desktop.

## 6. Cross-session coordination and A2A

- [A2A v1.0 specification](https://a2a-protocol.org/v1.0.0/specification) defines agent discovery through Agent Cards, messages and parts, tasks, artifacts, context, streaming and protocol bindings.
- [A2A project repository](https://github.com/a2aproject/A2A) is the canonical project home and protocol implementation ecosystem.
- [Google Cloud A2A overview](https://docs.cloud.google.com/agent-registry/a2a-protocol) explains the relationship between A2A and MCP and the task/context identifiers.
- [MCP 2026-07-28 specification](https://modelcontextprotocol.io/specification/2026-07-28/basic) defines JSON-RPC protocol foundations, versioning, authorization and tool/resource/prompt capabilities.

**Applied here:** a local capability directory and persistent task store model discovery, context/task separation, guarded task-state transitions, revision checks and artifact identity; a separate SQLite queue models leases, stable message identity, deduplication, retries and dead letters. These are domain-level teaching adapters, **not A2A v1.0 wire-protocol conformance**. The official protocol's canonical data model, bindings, auth, streaming/push and interoperability suite remain separate work. A2A is for agent-to-agent task interoperability; MCP is for applications to connect to context and tools. They are complementary, not substitutes.

## 7. Agent sandboxes

- [gVisor security introduction](https://gvisor.dev/docs/architecture_guide/intro/) explains its application-kernel approach and defense-in-depth isolation model.
- [Firecracker design](https://github.com/firecracker-microvm/firecracker/blob/main/docs/design.md) describes microVM isolation for multi-tenant workloads.
- [E2B documentation](https://docs.e2b.dev/) describes isolated managed sandboxes for agent code execution.

**Applied here:** timeout, output caps, temporary workspaces and best-effort process resource limits. This is not a hostile-code boundary. For untrusted execution use microVM/strong container isolation, network egress policy, credential isolation, syscall restrictions and resource quotas.

## 8. Test-time compute scaling

- [Self-consistency](https://arxiv.org/abs/2203.11171) samples diverse reasoning paths and selects by agreement.
- [Tree of Thoughts](https://arxiv.org/abs/2305.10601) explores branching and search over candidate thoughts.
- [Language Agent Tree Search](https://proceedings.mlr.press/v235/zhou24r.html) combines planning, acting, value estimates and environment feedback.
- [s1: Simple test-time scaling](https://aclanthology.org/2025.emnlp-main.1025/) studies budget forcing and test-time scaling.

**Applied here:** explicit budgets and comparable deterministic baselines for best-of-N, self-consistency voting, adaptive stopping, and bounded beam search. The local implementations are not faithful ToT, MCTS, LATS or s1 reproductions; each strategy must be evaluated with the same held-out tasks, calibrated verifier, cost model and repeated seeds.

## 9. Agent evaluations and trajectory grading

- [Inspect AI](https://inspect.aisi.org.uk/) provides an extensible evaluation framework for coding, agentic tasks, reasoning and multimodal evaluation.
- [AgentBench](https://arxiv.org/abs/2308.03688) studies interactive environments and multi-turn agent behavior.
- [τ-bench](https://arxiv.org/abs/2406.12045) evaluates tool-agent-user interaction using end-state database comparisons and pass@k reliability.
- [OpenHands benchmark suite](https://github.com/OpenHands/benchmarks) contains task families including SWE-bench, SWE-bench Pro, GAIA and Commit0.

**Applied here:** separate result checks and trajectory checks, exact terminal-state paths, side-effect-count assertions, pass@k, case-level evidence, severity/category reporting and reproducible fixtures. Local fixture results are not leaderboard results and should not be compared with external benchmarks without matching tasks, model, tools, seeds and scoring protocols.

## 10. RLVR, GRPO and process reward models

- [DeepSeekMath](https://arxiv.org/abs/2402.03300) introduces Group Relative Policy Optimization (GRPO).
- [DAPO](https://arxiv.org/abs/2503.14476) studies scalable open RL with decoupled clipping and dynamic sampling; [its code](https://github.com/BytedTsinghua-SIA/DAPO) is available.
- [verl](https://github.com/verl-project/verl) is an open-source LLM post-training framework.
- [Hugging Face TRL GRPO trainer](https://huggingface.co/docs/trl/main/grpo_trainer) documents GRPO training and agent environments.
- [Let's Verify Step by Step / PRM800K](https://arxiv.org/abs/2305.20050) presents process supervision; [dataset repository](https://github.com/openai/prm800k) contains step-level labels.

**Applied here:** transparent toy categorical-policy updates, verifiable synthetic rewards, a lexical PRM baseline and calibration metrics. No neural model weights are trained. For genuine RLVR/GRPO, use a training framework, pinned model/data versions, rollout isolation, verifier audits, KL/entropy monitoring and checkpointed training infrastructure.

## 11. Continual learning

- [Voyager](https://voyager.minedojo.org/) demonstrates an open-ended embodied agent that builds and reuses a skill library.
- [Reflexion](https://arxiv.org/abs/2303.11366) uses textual feedback and episodic reflection rather than updating model weights.
- [Generative Agents](https://arxiv.org/abs/2304.03442) combines memory, reflection and planning over experience.

**Applied here:** sequential task acquisition, bounded replay and explicit retention measurement. The reference learner is task-memory/replay logic, not weight-level continual learning; future work should add continual benchmarks, task-order ablations and forgetting metrics.

## 12. Software factories / dark factories

- [OpenHands Software Agent SDK](https://github.com/openhands/software-agent-sdk) provides agent APIs, tools, workspaces and ephemeral execution environments.
- [SWE-agent](https://github.com/SWE-agent/SWE-agent) demonstrates issue-driven software engineering agents; its maintainers currently recommend mini-SWE-agent for new work.
- [OpenHands benchmarks](https://github.com/OpenHands/benchmarks) offers real repository engineering task harnesses.
- [OpenAI harness engineering](https://openai.com/index/harness-engineering/) describes repository legibility, feedback loops, architecture enforcement and agent-generated tooling in an agent-first software workflow.

**Applied here:** spec-to-files generation, compiler/test/security gates and artifact manifests. A dark factory needs protected test policy, reproducible isolated workspaces, independent review and signed provenance; green toy tests do not establish production readiness.

## 13. Harness engineering

- [OpenAI — Harness engineering](https://openai.com/index/harness-engineering/) treats the repository as an agent interface and advocates discoverable knowledge, structural constraints, observability and tight feedback loops.
- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) provides agents, tools, handoffs, guardrails and tracing primitives.
- [OpenAI guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) distinguishes automated validation from approvals before side effects.
- [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents) gives composable workflow design principles.

**Applied here:** a centralized harness for model budgets, structured telemetry and tool guardrails. It remains a compact teaching runtime; production harnesses also need distributed tracing, secrets management, tenant isolation, policy-as-code and deployment lifecycle controls.

## 14. Spec-driven / brief engineering

- [GitHub Spec Kit documentation](https://github.github.com/spec-kit/) formalizes a Spec → Plan → Tasks → Implement flow and supports multiple coding agents.
- [Spec Kit repository](https://github.com/github/spec-kit) contains templates, scripts and agent integrations.

**Applied here:** structured brief validation and acceptance criteria. The portfolio's small schema is an adaptation, not a clone of Spec Kit; it deliberately keeps spec, plan, tests and generated implementation as distinct reviewable artifacts.

## 15. Graph and loop engineering

- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview) explains state graphs, conditional edges, durable execution and human-in-the-loop control.
- [Temporal design patterns](https://docs.temporal.io/design-patterns) describes child workflows, parallel execution, race patterns and durable workflow messaging.

**Applied here:** bounded directed graph execution with guarded cycles and explicit termination. A production graph engine requires checkpoint semantics, concurrency reducers, typed state, cancellation and resumable execution guarantees.

## 16. Self-improving memory and distillation

- [Letta memory](https://docs.letta.com/configuration/memory) covers inspectable memory structures and consolidation.
- [Mem0 architecture](https://github.com/mem0ai/mem0/blob/main/docs/core-concepts/how-it-works.mdx) separates memory extraction from retrieval and supports explicit update/delete semantics.
- [Graphiti](https://github.com/getzep/graphiti) models temporal knowledge graphs with provenance and historical queries.
- [Generative Agents](https://arxiv.org/abs/2304.03442) gives a research foundation for reflection and memory synthesis.

**Applied here:** normalized repeated episode extraction into review-gated candidate facts. Production memory needs conflict resolution, entity/time awareness, consent, deletion propagation, provenance and retrieval evaluation; frequency is not truth.

## 17. Long-horizon reliability

- [Temporal durable execution](https://docs.temporal.io/durable-execution) records workflow history and resumes after worker failure, with configurable retry policies and failure handling.
- [Temporal design patterns](https://docs.temporal.io/design-patterns) gives patterns for fan-out, retries and workflow messaging.
- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) provides checkpoint/store semantics and resumable agent state.

**Applied here:** local checkpoints, bounded retries, circuit breakers, idempotency and recovery guidance. The SQLite reference is single-host; production use needs durable orchestration, idempotent external APIs, transactional outbox/inbox patterns and operator recovery procedures.

## 18. Context engineering and compaction

- [Anthropic — Effective context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) discusses compaction, structured note-taking and multi-agent architectures for long-horizon tasks.
- [OpenAI Responses API — compact](https://developers.openai.com/api/reference/resources/responses/methods/compact) documents a provider-specific compaction endpoint.
- [Lost in the Middle](https://arxiv.org/abs/2307.03172) studies position sensitivity in long-context retrieval.

**Applied here:** priority-aware packing, protected constraints, budget accounting and explicit omitted-item reporting. Token estimation is approximate unless a provider tokenizer is used; summaries must retain citations, uncertainty and source links.

## 19. Model and token routing

- [LiteLLM router concepts](https://docs.litellm.ai/docs/router/learn/concepts) describes deployment filtering, strategy, retries, fallback groups, cooldowns and shared routing state.
- [OpenAI Agents SDK — models and providers](https://openai.github.io/openai-agents-python/) is a reference for provider/model configuration and agent runtime integration.

**Applied here:** capability filtering, context limits, cost estimates and deterministic tie-breaking. Production routing needs live price/tokenizer metadata, health checks, regional/data-governance constraints, concurrency limits, circuit breaking and real usage reconciliation.

## Research integrity checklist

Before claiming an implementation is research-grade or standard-compliant:

1. Pin the paper, specification version, dataset version and implementation commit.
2. Map each claimed technique to a concrete code path and test.
3. Document simplifications and omitted terms in the algorithm or protocol.
4. Reproduce baselines on the same data, seeds, models and compute budget.
5. Publish denominators, confidence intervals, cost, latency and failed cases.
6. Keep external benchmark scores separate from local fixture outcomes.


## Implementation playbook and executable labs

The operational guides for deploying real computer-use sessions and isolated code execution are [`CUA deployment`](../operations/cua-deployment.md) and [`sandbox deployment`](../operations/sandbox-deployment.md); they are intentionally separate from the local mock implementations. The [`research-to-implementation playbook`](implementation-playbook.md) defines maturity levels from deterministic baseline through provider integration, research reproduction and production operation. Every topic scenario is linked to source modules and regression tests; the suite runner generates workflow contracts, acceptance reports, lifecycle traces and checksums. Run it using `python -m agentlab topic-lab all --output-dir reports/topic-labs/latest`.

## Additional primary implementation references reviewed for v0.9.0

The following maintainer documentation was reviewed while expanding the benchmark, graph diagrams, tool policy, persistence and operational evidence. APIs evolve; pin versions and re-check compatibility before using them as dependencies.

| Area | Reference implementation / specification | Design lesson applied in this repository |
|---|---|---|
| Agent SDK primitives | [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Keep the orchestration surface small: agents, tools, handoffs, guardrails and traces. Expose adapters rather than hard-coding one SDK. |
| Multi-agent team patterns | [AutoGen SelectorGroupChat](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/selector-group-chat.html), [AutoGen Swarm](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/swarm.html) | Compare centralized turn selection with local capability handoffs; cap turns and define termination conditions. |
| Thread and cross-session memory | [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [LangGraph memory concepts](https://docs.langchain.com/oss/python/concepts/memory) | Separate thread checkpoints from long-term stores; make namespaces and data lifecycle explicit. |
| A2A wire model | [A2A v1.0 specification](https://a2a-protocol.org/v1.0.0/specification), [Agent Cards and task concepts](https://a2a-protocol.org/dev/specification/agent-card/) | Separate discovery descriptors, messages/parts, task/context identifiers, status transitions and artifacts. A local model is not protocol conformance. |
| Tool authorization | [MCP authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) | Bind tokens to the intended resource, separate client and upstream credentials, and audit user consent for sensitive data/actions. |
| Computer-use isolation | [Playwright browser contexts](https://playwright.dev/docs/browser-contexts) | Use isolated browser contexts as a minimum reproducibility boundary; a browser context alone is not an OS security sandbox. |
| Agent evaluations | [Inspect AI](https://inspect.aisi.org.uk/), [Inspect scorers](https://inspect.aisi.org.uk/scorers.html), [DeepEval trajectory evaluation](https://deepeval.com/docs/evaluation-trajectory-based-llm-evals) | Decompose evaluation into datasets, solvers/agents, tools, scorers and trajectory-level assertions. |
| Reproducible code-agent environments | [SWE-bench harness](https://www.swebench.com/SWE-bench/reference/harness/) | Pin environment images, patches, tests and instance IDs; be deliberate about cache keys and run IDs. |
| Sandboxing | [gVisor security model](https://gvisor.dev/docs/architecture_guide/security/), [Firecracker Jailer](https://github.com/firecracker-microvm/firecracker/blob/main/docs/jailer.md) | Treat host kernel exposure, filesystem mediation, network access, cgroups, identity and per-tenant isolation as separate controls. |
| Formal verification | [TLA+ tools / TLC](https://lamport.org/tla/tools.html), [TLC usage](https://docs.tlapl.us/using:tlc:start) | Static file checks are not model checking. Publish TLC command, state counts, invariant results and counterexamples when a checker is actually executed. |
| Training and process supervision | [TRL GRPO trainer](https://huggingface.co/docs/trl/grpo_trainer), [DeepSeekMath](https://arxiv.org/abs/2402.03300), [Let's Verify Step by Step](https://arxiv.org/abs/2305.20050) | Distinguish synthetic algorithm demonstrations from token-level training with real log probabilities, reference policies and labelled step rewards. |
| Routing | [LiteLLM routing strategies](https://docs.litellm.ai/docs/routing) | Model routing is a policy problem across capacity, latency, rate limits, budgets and health—not merely selecting the cheapest profile. |
| Observability | [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/), [manual instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) | Instrument applications with API-level spans/events and let deployment-specific SDK/exporters handle transport. |

## Benchmark design references

The v0.9 architecture benchmark is not a reproduction of any one evaluation framework. Its separation of dataset, simulator/solver, scorer, statistical reducer and evidence exporter is informed by [Inspect's composable evaluation model](https://inspect.aisi.org.uk/) and the [SWE-bench environment harness](https://www.swebench.com/SWE-bench/reference/harness/). Its trajectory evaluation boundary is informed by [DeepEval's trajectory-based evaluation guide](https://deepeval.com/docs/evaluation-trajectory-based-llm-evals). The benchmark's case-cluster bootstrap is an internal statistical design choice; it should be reviewed again when real-world datasets introduce multi-run, multi-task or hierarchical sampling.

## Additional software-factory and harness references (reviewed 2026-12-27)

- **OpenAI, Harness engineering: leveraging Codex in an agent-first world** — https://openai.com/index/harness-engineering/ . Architecture-by-contract, mechanically enforced dependency direction, and testable structural rules. Applied here as requirement traceability, AST import allowlists, and workflow-stage gates; not reproduced as a hosted Codex runtime.
- **OpenAI, Codex as a platform: build on the open agent harness** — https://developers.openai.com/blog/codex-as-a-platform . Describes the agent loop as tools, context, approvals, progress, recovery and product-owned application boundaries. Applied to the factory's separation of brief/policy control from generated execution and evidence reporting.
- **OpenAI Agents API, Architecture** — https://developers.openai.com/api/docs/guides/agents-api/architecture . Separates harness, execution environment and application server. Used as the architectural reference for keeping policy/run state in the factory control plane and generated code in a bounded execution subprocess.
- **OpenAI Agents API, Sandbox Agents** — https://developers.openai.com/api/docs/guides/agents/sandboxes . Explicit control-plane versus compute-plane boundary. The local factory does not claim to be an OS sandbox; a production adapter would move generated execution into a dedicated isolated compute plane.
- **SWE-agent paper and Agent-Computer Interface documentation** — https://arxiv.org/abs/2405.15793 and https://github.com/SWE-agent/SWE-agent/blob/main/docs/background/aci.md . Motivates structured repository inspection, syntax-aware edits, and concise tool feedback. Applied to separate generation, static checks, compilation, tests and CLI smoke stages.
- **Dagger documentation** — https://docs.dagger.io/getting-started/introduction/ . Reproducible local/CI execution as typed incremental DAG functions with explicit artifacts. Referenced for a future containerized build backend; the included implementation remains a dependency-free local runner.
- **OpenHands architecture and design principles** — https://github.com/openhands/openhands/blob/main/docs/architecture.md and https://docs.openhands.dev/sdk/arch/design . Informs separation of application/runtime concerns, immutable state and explicit sandbox boundaries.
- **NIST Secure Software Development Framework (SSDF), SP 800-218** — https://csrc.nist.gov/pubs/sp/800/218/final . Used as a security process reference for provenance, protected build inputs, integrity verification and release checks. The reference project is not represented as SSDF-certified.

### What these references changed in code

| Reference idea | Implementation change | Evidence |
|---|---|---|
| Contract-led harness architecture | Explicit brief schema, build plan and policy object | `src/agentlab/software_factory/brief.py`, `models.py` |
| Narrow tool / execution interface | Generated code uses allowlisted imports and blocked call patterns | `analyzer.py`, negative AST tests |
| Layered domain architecture | Generated package separates models, policy, scoring, service and CLI | Generated `src/riskguard/` tree |
| Reproducible build graph | Ordered gates and machine-readable stage events | `application.py`, `events.jsonl` |
| Independent artifact verification | Manifest verifies path containment, file sizes, SHA-256 and unexpected files | `artifacts.py`, manifest tamper tests |
| Bounded execution | Clean environment, timeout, output cap and best-effort POSIX resource limits | `runner.py`, timeout regression test |

The release factory deliberately does **not** execute model-generated arbitrary source. It uses a deterministic template so the code-generation system itself can be inspected and benchmarked reliably. A future LLM-backed generator must pass the same gates and should run in a separate hardened container/VM or remote sandbox.
