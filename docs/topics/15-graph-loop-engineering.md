# 15. Graph and loop engineering

![Executable workflow DAG](../figures/topics/graph-loop-engineering.png)

[Open SVG](../figures/topics/graph-loop-engineering.svg) · [Editable Graphviz source](../figures/topics/graph-loop-engineering.dot)

## Problem
Complex agents need conditional control flow, bounded retry/reflection loops, clear stop conditions, and inspectable state transitions. A free-form while loop is difficult to audit and can run forever.

## Implementation
`GraphWorkflow` receives uniquely named nodes and directed edges with guard functions. Each node transforms a dictionary state; the engine records the node sequence, catches node/guard exceptions, stops when the predicate passes or no edge is eligible, and enforces a maximum step count. Edge order is deterministic, so the first eligible edge is selected.

## Run

```bash
python -m agentlab demo graph-loops
```

## Inspect
The sample plan/validate loop checks whether it has converged. It records the state, ordered node trace, number of steps, and termination reason. Tests cover successful stop conditions and max-step behaviour.

## Design rules
Every loop needs an iteration cap, progress measure, idempotent side effects, checkpoint strategy, cancellation signal, and explicit exhaustion behaviour. Retry only transient failures. A review loop should not be able to change its acceptance criteria to make itself pass.

## Production extension
Add typed state models, persisted checkpoints, workflow versioning, compensation steps, timeout/cancellation propagation, per-node budgets, graph visualization, deadlock detection, and state transition auditing. For distributed orchestration, use durable workflow infrastructure rather than a process-local dictionary.

## Research
- [ReAct (Yao et al., 2022)](https://arxiv.org/abs/2210.03629) is an early reasoning/action loop pattern.
- [Building effective agents](https://www.anthropic.com/research/building-effective-agents) discusses when to choose workflows versus autonomous agents.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`15-graph-loop-engineering/README.md`](../../examples/topic-labs/15-graph-loop-engineering/README.md). Its [`scenario.json`](../../examples/topic-labs/15-graph-loop-engineering/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab graph-loop-engineering --output-dir reports/topic-labs/graph-loop-engineering
```

Primary references:
- [1](https://docs.langchain.com/oss/python/langgraph/overview)
- [2](https://docs.langchain.com/oss/python/langgraph/persistence)
- [3](https://docs.temporal.io/design-patterns)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
