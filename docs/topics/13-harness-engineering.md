# 13. Harness engineering

![Executable workflow DAG](../figures/topics/harness-engineering.png)

[Open SVG](../figures/topics/harness-engineering.svg) · [Editable Graphviz source](../figures/topics/harness-engineering.dot)

## Problem
The model is only one part of an agent system. The harness controls prompts, tools, budgets, routing, safety, retries, memory, event capture, and termination. Weak harnesses allow a capable model to become an unreliable system.

## Implementation
`AgentHarness` checks an estimated token budget before provider calls and records requests, usage, budget rejection, and provider overruns. `ToolRegistry` requires explicit registration, validates argument shapes and Python types, and uses a fail-closed `ToolPolicy`. High-risk tools require an HMAC-signed approval grant bound to the exact tool name, canonical arguments and expiry. The grant demonstrates action-binding, but a production application must issue it only after a trusted human approval event and must enforce authorization again at the service boundary. `RunRecorder` writes JSONL events, redacts common API-key patterns, and creates SHA-256 artifact manifests.

## Run

```bash
python -m agentlab demo harness
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/harness-run
```

## Inspect
Look at harness token estimates versus actual provider-reported usage; tool decision outcomes; event sequence IDs; run IDs; and artifact hashes. A manifest proves file identity, not the semantic correctness of the content.

## Failure modes
Budget overrun, malformed tool arguments, missing tool registration, unauthorized action, secret exposure in trace text, unhandled provider errors, and partial artifact writes are explicitly considered. Redaction patterns are best-effort and are not a replacement for secret handling discipline.

## Production extension
Use provider-specific tokenizers, rate limits, concurrency controls, spend ledgers, distributed traces, prompt/version management, strict JSON schema validation, policy decision logs, secret managers, PII redaction, cancellation propagation, and safe model fallback. Track per-run cost and stop conditions.

## Research
- [ReAct (Yao et al., 2022)](https://arxiv.org/abs/2210.03629) combines reasoning and action.
- [Toolformer (Schick et al., 2023)](https://arxiv.org/abs/2302.04761) explores model-directed API use.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`13-harness-engineering/README.md`](../../examples/topic-labs/13-harness-engineering/README.md). Its [`scenario.json`](../../examples/topic-labs/13-harness-engineering/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab harness-engineering --output-dir reports/topic-labs/harness-engineering
```

Primary references:
- [1](https://openai.com/index/harness-engineering/)
- [2](https://openai.github.io/openai-agents-python/)
- [3](https://www.anthropic.com/research/building-effective-agents)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
