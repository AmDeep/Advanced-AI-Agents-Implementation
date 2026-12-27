# Research-to-implementation map

The references below are used as architectural inputs, not as evidence that this repository is feature-equivalent to the cited projects. Prefer the original papers/specifications and official docs when implementing a production integration. Record the exact accessed version in an ADR before changing a protocol or external API.

| Topic | Primary reference / implementation | What to study | Local implementation and deliberate boundary |
|---|---|---|---|
| Agent swarms | [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/), [AutoGen GraphFlow](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/graph-flow.html) | tool ownership, handoffs, orchestration graph and observability | `topic_projects/agent_swarms.py`; deterministic specialist workflow, not LLM agents |
| Persistent agents | [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence/), [Letta memory](https://docs.letta.com/configuration/memory) | thread checkpoints versus cross-thread memory, explicit memory lifecycle and review | `persistent_agents.py`, `memory.py`; SQLite teaching implementation |
| Formal verification | [TLA+](https://lamport.azurewebsites.net/tla/tla.html), [TLC](https://github.com/tlaplus/tlaplus) | transition systems, invariants, safety/liveness and counterexamples | `verification.py`, `formal/*.tla`; Python exploration + model artifacts; TLC is optional and not claimed to have run |
| Graders and meta-verification | [Inspect AI](https://inspect.aisi.org.uk/) | task/dataset/solver/scorer separation, grader reliability | `grading.py`, `grader_meta.py`; adversarial calibration fixture, no human-label claim |
| CUA | [OpenAI computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use), [Anthropic computer use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool) | driver boundary, screenshots, approval, session lifecycle and postcondition checks | `cua.py`; controlled mock desktop only |
| A2A | [A2A specification v1.0](https://a2a-protocol.org/v1.0.0/specification/) | agent cards, tasks, messages, context, artifacts, streaming and push notifications | `a2a.py`, `topic_projects/a2a_coordination.py`; local domain adapter, not wire-compatible |
| Sandboxes | [gVisor architecture](https://gvisor.dev/docs/architecture_guide/intro/), [OpenHands SDK architecture](https://github.com/OpenHands/docs/blob/main/sdk/arch/overview.mdx) | user/kernel boundary, workspace isolation and separation of SDK/tools/workspace/server packages | `sandbox.py`; best-effort subprocess harness, not a secure sandbox |
| Test-time compute | [Scaling test-time compute optimally](https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b623663fd9b874366f3ce019fdfdd44-Abstract-Conference.html), [verification-aware search](https://proceedings.mlr.press/v267/zhao25a.html) | adaptive search budget, verifier quality and compute allocation | `scaling.py`, `test_time_compute.py`; deterministic candidate fixture |
| Agent evaluation | [Inspect AI](https://inspect.aisi.org.uk/) | task datasets, solvers, scorers, tool transcripts and repeatable evaluation | `evaluation.py`, `trajectory_audit.py`; local fixtures, not a benchmark leaderboard |
| RLVR / GRPO / PRM | [TRL GRPO trainer](https://huggingface.co/docs/trl/grpo_trainer), [TRL docs](https://huggingface.co/docs/trl/) | group-relative advantages, verifiable rewards, reward-model interfaces and training controls | `learning.py`; synthetic arithmetic mechanics, no neural training |
| Continual learning | [Continual learning survey resources](https://github.com/ContinualAI/continual-learning-papers) | task-stream protocols, replay, retention and forgetting metrics | `learning.py`, `continual_learning.py`; toy stream fixture |
| Software factories | [OpenHands SDK architecture](https://github.com/OpenHands/docs/blob/main/sdk/arch/overview.mdx), [SWE-agent](https://github.com/SWE-agent/SWE-agent) | agent/workspace/tool separation, repository interaction, test feedback loop | `factory.py`, `software_factory.py`; deterministic generated package fixture |
| Harness engineering | [OpenAI Agents SDK tracing](https://openai.github.io/openai-agents-python/tracing/), [OpenAI agent SDK guide](https://developers.openai.com/api/docs/guides/agents/sdk) | tool contracts, trace spans, guardrails and handoffs | `harness.py`, `tools.py`, `engine/security.py`; local broker and journal |
| Spec-driven engineering | [OpenAPI Specification](https://spec.openapis.org/oas/latest.html), [JSON Schema](https://json-schema.org/specification) | schema-first contracts, requirement traceability and validation | `specs.py`, `spec_driven.py`, `schemas/`; local brief contracts |
| Graph / loop engineering | [AutoGen GraphFlow](https://microsoft.github.io/autogen/dev/user-guide/agentchat-user-guide/graph-flow.html), [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | graph execution, conditional routing, state updates, cycles and termination | `graph.py`, `graph_loop.py`; bounded single-process graph |
| Memory distillation | [Letta memory and dreaming](https://docs.letta.com/configuration/memory), [LangGraph long-term stores](https://docs.langchain.com/oss/python/langgraph/persistence/) | episodic/semantic memory, provenance, review and consolidation | `distillation.py`, `memory_distillation.py`; explicit local review gate |
| Long-horizon reliability | [Temporal durable execution](https://docs.temporal.io/durable-execution) | event history, retry, replay, heartbeats and deterministic workflow recovery | `reliability.py`, `engine/`; local SQLite patterns, no cluster durability |
| Context engineering | [OpenHands SDK architecture](https://github.com/OpenHands/docs/blob/main/sdk/arch/overview.mdx), [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence/) | context condensation, memory boundaries, state and tool observations | `context.py`, `context_engineering.py`; token estimate is approximate |
| Model/token routing | [LiteLLM routing](https://docs.litellm.ai/docs/routing), provider API documentation | capability routing, fallback, rate limits, spend tracking, provider-specific token use | `routing.py`, `engine/providers.py`; fixture costs are synthetic |

## How references influenced design

1. Separate an agent's control logic from tools and workspace execution; the workflow engine, broker and vertical apps have distinct contracts.
2. Treat thread/session checkpointing and cross-session memory as separate persistence scopes.
3. Keep model outputs and retrieved/browser content untrusted; only application-owned policy can authorize tools.
4. Evaluate graders on labelled cases before trusting their scores. The reference grader fixture intentionally fails.
5. Keep CUA's environment driver in application control, require approval for consequential actions and verify final state.
6. Use durable event histories and idempotency for restart/resume, while documenting the crash window around external side effects.
7. Track the verifier as a component with its own quality and calibration requirements when scaling test-time search.
8. Distinguish synthetic algorithm mechanics from full neural training or live model performance.

## Version discipline

The A2A documentation referenced above is v1.0.0. Provider APIs and SDK interfaces evolve; do not assume current online guides describe every historical model or SDK version. Before upgrading, pin the dependency, record the version, run the repository's contract tests, and update the ADR and compatibility note.

## Evaluation, observability and product-level release gates

| Concern | External reference | Adopted engineering pattern | Local implementation boundary |
|---|---|---|---|
| Agent evaluation harness | [Inspect AI](https://inspect.aisi.org.uk/) | Versioned tasks, solvers, scorers, transcripts and repeatable runs | Evaluation Workbench uses labelled JSONL fixtures and deterministic graders; it does not claim Inspect compatibility |
| Workflow telemetry | [OpenTelemetry signals](https://opentelemetry.io/docs/concepts/signals/) | Keep traces, metrics and logs separable; export via vendor-neutral adapters | `engine.telemetry` exposes memory, JSONL, composite and Logs API sinks; the SQLite journal remains authoritative |
| Durable workflow recovery | [Temporal durable execution](https://docs.temporal.io/durable-execution) | Persist workflow history, make retries/replay explicit, and design side effects for idempotency | Local SQLite/DAG runtime only; no distributed scheduler or Temporal protocol implementation |
| Browser test isolation | [Playwright BrowserContext](https://playwright.dev/docs/browser-contexts) | Isolate browser state per task/test and clean it up | CUA lab is a mock action space; deployment guide describes a separately managed real browser session |
| Agent orchestration | [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Explicit agents, tools, handoffs, guardrails and tracing | Local interfaces remain provider-neutral; optional adapters should map rather than imitate SDK internals |

### Research-to-code rule

Every external reference should resolve to a documented design decision, code boundary, test, or explicit non-adoption. References are not evidence that the local project implements the referenced product. Re-check upstream documentation and versions before using any adapter in production.

## Software factories, harness engineering and spec-to-release automation

The `agentlab.software_factory` package is the standalone vertical implementation for this theme. Its module boundaries are `brief`, `models`, `generator`, `analyzer`, `runner`, `artifacts` and `application`. It implements strict brief validation, a build plan, deterministic multi-file generation, AST policy checks, named requirement-to-test mapping, bounded compilation/testing, a generated CLI smoke test, event evidence and independently verifiable hashes. The [project guide](../projects/software-delivery-factory.md) explains the complete flow.

Relevant external design references: [OpenAI harness engineering](https://openai.com/index/harness-engineering/), [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform), [SWE-agent ACI](https://github.com/SWE-agent/SWE-agent/blob/main/docs/background/aci.md), [Dagger](https://docs.dagger.io/getting-started/introduction/), [OpenHands architecture](https://github.com/openhands/openhands/blob/main/docs/architecture.md), and [NIST SSDF SP 800-218](https://csrc.nist.gov/pubs/sp/800/218/final).

Evidence boundary: deterministic templates, local AST checks and a bounded subprocess are not a production dark factory and not a secure hostile-code sandbox. A production build backend must use disposable OS-enforced isolation, pinned dependencies, artifact signing and provenance attestations.
