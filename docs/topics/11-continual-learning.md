# 11. Continual learning

![Executable workflow DAG](../figures/topics/continual-learning.png)

[Open SVG](../figures/topics/continual-learning.svg) · [Editable Graphviz source](../figures/topics/continual-learning.dot)

## Problem
An agent that learns new tasks may forget previous skills, absorb incorrect feedback, or retain information that should have been removed. Continual learning requires a clear task definition, replay strategy, retention evaluation, and rollback path.

## Implementation
`ContinualLearner` stores task-target pairs and a bounded FIFO `ReplayBuffer`. Sampling is deterministic given a seed. `evaluate_retention` compares remembered targets with a reference set and reports retained and forgotten tasks.

## Run

```bash
python -m agentlab demo continual-learning
```

## Inspect
The demo learns two earlier tasks, receives two newer tasks, and measures retention using a replay buffer of fixed capacity. The task memory and rehearsal buffer are kept separate in the implementation so reviewers can inspect what is retained.

## Limitations
The learner does not update neural weights, detect drift, maintain adapters, preserve skill composition, or learn from production data. Exact target matching is a toy retention metric.

## Production extension
Add task-distribution versioning, drift detection, replay selection (reservoir/importance/coverage), rehearsal privacy filters, targeted forgetting, regression suites, rollback checkpoints, model lineage, and catastrophic-forgetting metrics. Keep learning data isolated from evaluation holdouts.

## Research
- [Voyager: An Open-Ended Embodied Agent with LLMs (2023)](https://arxiv.org/abs/2305.16291) explores continual skill acquisition.
- [Reflexion (2023)](https://arxiv.org/abs/2303.11366) offers a non-weight-updating verbal feedback mechanism.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`11-continual-learning/README.md`](../../examples/topic-labs/11-continual-learning/README.md). Its [`scenario.json`](../../examples/topic-labs/11-continual-learning/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab continual-learning --output-dir reports/topic-labs/continual-learning
```

Primary references:
- [1](https://voyager.minedojo.org/)
- [2](https://arxiv.org/abs/2303.11366)
- [3](https://arxiv.org/abs/2310.08560)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
