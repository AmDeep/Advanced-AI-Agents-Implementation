# 16. Self-improving memory and distillation

![Executable workflow DAG](../figures/topics/self-improving-memory.png)

[Open SVG](../figures/topics/self-improving-memory.svg) · [Editable Graphviz source](../figures/topics/self-improving-memory.dot)

## Problem
Episodic history can become too large to retrieve. Distillation identifies repeated patterns and promotes higher-level facts, but noisy feedback or cross-tenant aggregation can turn one mistake into persistent harmful behaviour.

## Implementation
`distill_repeated_patterns` normalizes repeated episode text, retains source record IDs, computes a simple frequency-based confidence, supports session scoping, and marks every candidate as requiring human review. `promote_distilled_fact` refuses to store a semantic fact unless an approving identity is supplied and at least two source records support it.

## Run

```bash
python -m agentlab demo memory-distillation
```

## Inspect
The demo adds repeated facts across sessions, runs frequency-based distillation, and prints the candidate text, source IDs, confidence, and review requirement. The memory system does not silently convert a candidate into policy.

## Failure modes
- Duplicate phrasing is not the same as independent evidence.
- Contradictory statements may both be frequent.
- Frequency confidence is not a calibrated probability.
- A multi-user memory store must not distill across tenant boundaries.
- Deleting source episodes should trigger provenance-aware deletion/rebuild of derived facts.

## Production extension
Add source-quality weights, contradiction detection, temporal decay, recency, semantic clustering, deduplication, human approval workflows, review expiry, provenance DAGs, targeted deletion propagation, and red-team tests for malicious memory poisoning.

## Research
- [Generative Agents (2023)](https://arxiv.org/abs/2304.03442) uses reflection and memory synthesis.
- [MemGPT (2023)](https://arxiv.org/abs/2310.08560) explores multi-tier context and memory.
- [AMA-Bench (ICML 2026)](https://proceedings.mlr.press/v306/zhao26bs.html) evaluates memory over long interaction trajectories, not only dialogue recall.
- [Agent Memory Distillation (Findings of EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.2407/) studies hierarchical workflow, subtask, and function memories distilled from teacher trajectories.
- [Reflexion (2023)](https://arxiv.org/abs/2303.11366) stores feedback in episodic memory.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`16-self-improving-memory/README.md`](../../examples/topic-labs/16-self-improving-memory/README.md). Its [`scenario.json`](../../examples/topic-labs/16-self-improving-memory/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab self-improving-memory --output-dir reports/topic-labs/self-improving-memory
```

Primary references:
- [1](https://docs.letta.com/configuration/memory)
- [2](https://github.com/mem0ai/mem0)
- [3](https://github.com/getzep/graphiti)
- [4](https://arxiv.org/abs/2304.03442)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
