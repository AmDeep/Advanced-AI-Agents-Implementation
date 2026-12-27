# Further reading and primary references

The repository's demos are deliberately small and self-contained. The following primary references are useful for going deeper; the code does not claim to implement every paper or standard in full.

## Agent communication and tool use

- [A2A protocol](https://a2a-protocol.org/latest/): protocol material for communicating between independent agents.
- [Model Context Protocol](https://modelcontextprotocol.io/introduction): tool and context server integration patterns.
- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629): reasoning/acting loop framing.

## Evaluation and reward learning

- [DeepSeekMath (GRPO)](https://arxiv.org/abs/2402.03300): group relative policy optimization in the context of reasoning models.
- [Let's Verify Step by Step](https://arxiv.org/abs/2305.20050): process supervision and process reward models.
- [RewardBench](https://arxiv.org/abs/2403.13787): reward model evaluation.
- [AgentBench](https://arxiv.org/abs/2308.03688): benchmark framing for LLM agents.
- [UltraHorizon (ICML 2026)](https://proceedings.mlr.press/v306/luo26ai.html): ultra-long-horizon agent benchmark.
- [AMA-Bench (ICML 2026)](https://proceedings.mlr.press/v306/zhao26bs.html): long-horizon memory evaluation.
- [OSWorld 2.0 (2026)](https://arxiv.org/abs/2606.29537) and [OSWorld-Pro (2026)](https://arxiv.org/abs/2609.24890): long-horizon and process-based computer-use evaluation.
- [Agentic Model Checking (2026)](https://arxiv.org/abs/2605.21434): agent proposals checked by bounded model checking.
- [GRPO dynamics analysis (ICML 2026)](https://proceedings.mlr.press/v306/mroueh26a.html): reward normalization and regularization analysis.

## Memory and continual improvement

- [Agent Memory Distillation (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.2407/): hierarchical workflow, subtask, and function memory distilled from successful teacher trajectories.
- [Agent Memory: Characterization and System Implications of Stateful Long-Horizon Workloads (2026)](https://arxiv.org/abs/2606.06448): system-oriented memory workload characterization.

## Verification and reliability

- [TLA+](https://lamport.azurewebsites.net/tla/tla.html): formal specification of concurrent and distributed systems.
- [Hypothesis](https://hypothesis.readthedocs.io/): property-based testing for Python.
- [OpenTelemetry](https://opentelemetry.io/docs/): traces, metrics, and logs across distributed systems.

## Protocol versions reviewed 2026-12-27

- [A2A v1.0 specification](https://a2a-protocol.org/latest/specification/) and [v1.0 announcement](https://a2a-protocol.org/latest/announcing-1.0/) (2026-03-12).
- [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28), including current protocol structure and versioning.

## Groq integration

- [Groq Python SDK](https://github.com/groq/groq-python)
- [Groq API reference](https://console.groq.com/docs/api-reference)
- [Groq text generation docs](https://console.groq.com/docs/text-chat)

The live adapter uses the official chat-completions interface and the `GROQ_API_KEY` environment variable. Verify model names, request limits, and current provider behavior against the official docs before deployment.

For a source-by-source map that ties references to concrete local modules, scope boundaries, and next production steps, see the [research-to-implementation map](research/reference-implementation-map.md).
