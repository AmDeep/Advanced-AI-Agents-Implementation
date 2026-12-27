# 18. Context engineering and compaction

![Executable workflow DAG](../figures/topics/context-engineering.png)

[Open SVG](../figures/topics/context-engineering.svg) · [Editable Graphviz source](../figures/topics/context-engineering.dot)

## Problem
An agent's context window is finite. Packing every transcript, tool result, and memory item increases cost and may obscure critical constraints. Compaction must preserve safety-critical information and report omissions.

## Implementation
`ContextManager` takes items with unique IDs, text, priority, protected flag, and category. It includes all protected items first, fails if protected material cannot fit, then adds optional items by descending priority and deterministic ID order. It estimates tokens using a character heuristic and measures the final serialized representation including labels.

## Run

```bash
python -m agentlab demo context-compaction
```

## Inspect
Check included and omitted IDs, estimated token use, budget, and whether protected constraints survived. The compactor does not cut an item midway; an item is included whole or omitted whole.

## Failure modes
Approximate token estimates may diverge from real tokenizers. Priority values may encode bias. A protected context set can itself exceed the budget. Stale facts may outrank recent evidence unless metadata/priority is maintained.

## Production extension
Use provider-specific tokenizers, prompt templates with stable prefixes, context cache awareness, recency/relevance/authority features, source citations, contradiction handling, semantic summaries with links to originals, and post-compaction semantic regression tests. Safety instructions and user intent should be protected from lossy summarization.

## Research
- [MemGPT (Packer et al., 2023)](https://arxiv.org/abs/2310.08560) studies virtual context management.
- [Lost in the Middle (Liu et al., 2023)](https://arxiv.org/abs/2307.03172) examines position effects in long-context use.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`18-context-engineering/README.md`](../../examples/topic-labs/18-context-engineering/README.md). Its [`scenario.json`](../../examples/topic-labs/18-context-engineering/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab context-engineering --output-dir reports/topic-labs/context-engineering
```

Primary references:
- [1](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- [2](https://developers.openai.com/api/reference/resources/responses/methods/compact)
- [3](https://arxiv.org/abs/2307.03172)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
