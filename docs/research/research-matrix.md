# Research-to-Implementation Matrix

The matrix connects selected papers/standards to the portfolio modules and makes clear where the code is illustrative rather than a faithful reproduction. Reference review date: **2026-12-27**. Protocol versions and benchmark leaderboards move quickly; re-check the primary source before using any interoperability or performance claim.

| Research / standard | Area | Related code | What this repository takes from it | What it does not claim |
|---|---|---|---|---|
| [ReAct](https://arxiv.org/abs/2210.03629) | Reasoning + acting loops | `orchestration.py`, `tools.py`, `harness.py` | Separate reasoning/planning, actions, and observations | Does not reproduce the paper's prompting or benchmark results |
| [Toolformer](https://arxiv.org/abs/2302.04761) | Tool-use learning | `tools.py`, `runtime.py` | Explicit tool definitions and call boundaries | No self-supervised tool-call training |
| [Generative Agents](https://arxiv.org/abs/2304.03442) | Memory and reflection | `memory.py`, `distillation.py` | Episodic storage and reviewed memory candidates | No learned retrieval/ranking architecture |
| [Reflexion](https://arxiv.org/abs/2303.11366) | Verbal feedback and reflection | `memory.py`, `evaluation.py` | Store outcomes and use them in subsequent work | No reproduction of reported task gains |
| [MemGPT](https://arxiv.org/abs/2310.08560) | Tiered memory | `memory.py`, `context.py` | Persistent memory and bounded context selection | No virtual context paging or exact MemGPT policy |
| [AgentBench](https://arxiv.org/abs/2308.03688) | Agent evaluation | `benchmark.py`, `evaluation.py` | Case-based evaluation and repeatable scores | No AgentBench tasks or leaderboard scores included |
| [WebArena](https://arxiv.org/abs/2307.13854) | Web task benchmark | `cua.py`, `evaluation.py` | Observe/act/check design principles | Mock desktop is not a WebArena environment |
| [SWE-agent](https://arxiv.org/abs/2405.15793) | Software engineering agents | `factory.py`, `harness.py` | Explicit interfaces, tool constraints, test feedback | No SWE-bench result or repository repair claim |
| [DeepSeekMath / GRPO](https://arxiv.org/abs/2402.03300) | Group-relative policy optimization | `learning.py` | Group reward normalization, clipping and KL illustration | Not token-level model optimization or reproduced training |
| [Let's Verify Step by Step](https://arxiv.org/abs/2305.20050) | Process supervision | `learning.py`, `grading.py` | Score intermediate steps and inspect errors | No trained process reward model |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) | Long-context behavior | `context.py` | Priority-based context budgeting and preservation | No empirical claim about transformer attention behavior |
| [A2A Protocol v1.0](https://a2a-protocol.org/v1.0.0/specification) | Inter-agent interoperability | `a2a.py`, `memory.py`, `orchestration.py`, `formal/AgentTaskLifecycle.tla` | Local capability discovery, context/task separation, guarded task states, artifact identity, durable message delivery | Local domain profile is not A2A v1.0 conformance; no official bindings, peer auth, streaming, push or interop suite |
| [Model Context Protocol 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) | Tool/context interoperability | `tools.py` | Typed, explicit local tool descriptions and fail-closed allowlisting | No MCP JSON-RPC client/server or authorization implementation |
| [OpenAI computer-use guide](https://developers.openai.com/api/docs/guides/tools-computer-use) | CUA safety | `cua.py` | Allowlisted actions, action limits, verification | No real browser/desktop connection |
| [OSWorld 2.0 (2026)](https://arxiv.org/abs/2606.29537) and [OSWorld-Pro (2026)](https://arxiv.org/abs/2609.24890) | Long-horizon and process-level CUA evaluation | `cua.py`, `trajectory_audit.py` | Treat each interaction and subgoal as evidence, not only final state | No OSWorld tasks, screenshots, environment or benchmark scores bundled |
| [UltraHorizon (ICML 2026)](https://proceedings.mlr.press/v306/luo26ai.html) | Ultra-long-horizon agent evaluation | `benchmark.py`, `reliability.py` | Fixed tasks, trajectory evidence, checkpoints, failure modes | Local fixture is far smaller and is not a reproduction |
| [OpenTelemetry](https://opentelemetry.io/docs/) | Observability | `observability.py` | Structured event records and artifact hashes | No OTLP exporter or collector |
| [TLA+](https://lamport.azurewebsites.net/tla/tla.html) | Formal methods | `verification.py`, `formal/AgentQueue.tla`, `formal/AgentTaskLifecycle.tla` | Explicit state transitions, abstract queue lease model and local task lifecycle model | Python checker is not a TLA+ parser; TLC must be run separately |
| [Agentic Model Checking (2026)](https://arxiv.org/abs/2605.21434) and [Lean4Agent (2026)](https://arxiv.org/abs/2606.06523) | Formal verification of agent-produced systems/workflows | `verification.py`, `trajectory_audit.py` | Separate agent-proposed changes from deterministic invariant checks | Does not invoke BMC, Lean, proof assistants or verify generated production code |
| [AMA-Bench (ICML 2026)](https://proceedings.mlr.press/v306/zhao26bs.html) | Long-horizon agent memory evaluation | `memory.py`, `distillation.py`, `context.py` | Track source provenance and assess memory as interaction history, not only chat | Does not implement AMA-Bench, causality-graph retrieval or its datasets |
| [Agent Memory Distillation (Findings EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.2407/) | Hierarchical memory distillation | `distillation.py`, `memory.py` | Keep workflow patterns and memory candidates traceable to source episodes | Local extraction is frequency-based and human-review-gated, not teacher/student distillation |
| [GRPO dynamics analysis (ICML 2026)](https://proceedings.mlr.press/v306/mroueh26a.html) | RLVR/GRPO theory | `learning.py` | Expose group reward normalization and KL regularization assumptions | Synthetic categorical code is not a neural GRPO implementation |

## Reading protocol

For every new research-inspired feature:

1. Read the primary paper/specification, not only a blog summary.
2. Record the version/date and any changed API or benchmark protocol.
3. Map the specific idea to the source module and tests.
4. Label adaptations, omissions, and assumptions.
5. Never attribute a result from a paper to the local demo.
6. Re-run the relevant evaluation after every behavior change.

## Additional references

See [`../research-and-reading.md`](../research-and-reading.md) for categorized links and provider documentation. The expanded topic-by-topic bibliography, implementation takeaways, version caveats and lifecycle notes are in [`source-catalog.md`](source-catalog.md). Each lab has a runnable contract and workflow walkthrough under [`examples/topic-labs/`](../../examples/topic-labs/README.md). The research-to-implementation maturity criteria are in [`implementation-playbook.md`](implementation-playbook.md).

Benchmark and model details change; check official source documents at the time of use.
