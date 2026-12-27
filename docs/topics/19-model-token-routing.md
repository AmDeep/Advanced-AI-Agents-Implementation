# 19. Model and token routing

![Executable workflow DAG](../figures/topics/model-token-routing.png)

[Open SVG](../figures/topics/model-token-routing.svg) · [Editable Graphviz source](../figures/topics/model-token-routing.dot)

## Problem
Different models have different capability, context, latency, and price profiles. Routing should select a compatible route under explicit limits rather than always sending every task to the largest model.

## Implementation
`ModelProfile` declares provider, capabilities, input/output prices per million tokens, expected latency, and context size. `ModelRouter` infers a basic required capability or accepts an explicit set, checks context and cost ceilings, and selects the cheapest eligible model with latency and name tie-breakers. `estimate_tokens` is deliberately approximate and is labelled as such.

## Run

```bash
python -m agentlab demo model-routing
```

## Inspect
The route decision includes selected model, capability requirement, estimated input tokens, maximum output tokens, and estimated dollar cost. The demo uses deterministic providers and illustrative profiles; it does not contact a model API.

## Failure modes
Incorrect capability labels, stale model pricing, tokenizer mismatch, context-window truncation, latency outliers, and routing loops. A low-price model that cannot satisfy the task is not a valid route.

## Production extension
Use real model cards and measured task-specific capability, current provider pricing, exact tokenizer counts, live latency/circuit data, rate-limit awareness, fallback chains, provider health checks, tenant budgets, and model-version pinning. Evaluate route quality against a fixed workload and report spend/success trade-offs.

## References
- [Groq API reference](https://console.groq.com/docs/api-reference)
- [OpenAI API documentation](https://developers.openai.com/api/docs/)
- [Anthropic model documentation](https://docs.anthropic.com/)


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`19-model-token-routing/README.md`](../../examples/topic-labs/19-model-token-routing/README.md). Its [`scenario.json`](../../examples/topic-labs/19-model-token-routing/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab model-token-routing --output-dir reports/topic-labs/model-token-routing
```

Primary references:
- [1](https://docs.litellm.ai/docs/router/learn/concepts)
- [2](https://docs.vllm.ai/)
- [3](https://developers.openai.com/api/docs/guides/agents/sdk)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
