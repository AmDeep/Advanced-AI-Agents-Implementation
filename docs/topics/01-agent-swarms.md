# 01. Agent swarms

![Executable workflow DAG](../figures/topics/agent-swarms.png)

[Open SVG](../figures/topics/agent-swarms.svg) · [Editable Graphviz source](../figures/topics/agent-swarms.dot)

## Problem
One agent is a poor fit when a task contains independent research, design, critique, implementation, and validation activities. A swarm should parallelize work without losing ownership, result traceability, or deterministic aggregation.

## Implementation
`AgentTask` declares a unique task ID, objective, and target role. `Agent` accepts either a model provider or a deterministic specialist handler. `AgentSwarm` routes by role, caps concurrency, isolates worker exceptions, and returns results in original task order even though workers finish out of order. Duplicate task IDs and duplicate role registrations are rejected because they make result routing ambiguous.

The invoice-quality workflow uses three actual deterministic specialist handlers: planner, risk reviewer, and acceptance auditor. The planner proposes staged execution, the risk reviewer uses profile metrics, and the acceptance auditor derives a verification checklist from the brief. The data transformation itself remains governed by deterministic tools; agent prose is not treated as evidence.

## Run

```bash
python -m agentlab demo swarm
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/swarm-review
```

## Inspect
The demo output includes task IDs, role names, success flags, contributions, and ordered aggregation. The end-to-end `run_summary.json` contains specialist review outputs. Tests cover result ordering, unknown roles, duplicate IDs, and provider/handler failure isolation.

## Failure modes and controls
- **Role unavailable:** result is marked unsuccessful; the orchestrator must not silently drop the task.
- **Worker exception:** captured as an unsuccessful result, not allowed to terminate unrelated work.
- **Duplicate task ID:** rejected before execution.
- **Excessive fan-out:** `max_workers` bounds concurrent tasks.
- **Untrusted agent output:** must pass deterministic checks, policy gates, and acceptance tests before side effects.

## Production extension
Add deadlines, cancellation, per-agent token/cost budgets, structured output schemas, shared run IDs, distributed tracing, queue backpressure, capability-based dispatch, quorum/consensus policies, and explicit partial-completion semantics. Measure marginal quality per additional agent; parallelism is not automatically better.

## Research
- [Building effective agents (Anthropic Engineering, 2024)](https://www.anthropic.com/research/building-effective-agents) discusses composable orchestration patterns.
- [CAMEL: Communicative Agents for Mind Exploration of Large Scale Socially Interactions (2023)](https://arxiv.org/abs/2303.17760) explores role-playing agents.
- [AgentBench (2023)](https://arxiv.org/abs/2308.03688) motivates evaluation across interactive agent environments.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`01-agent-swarms/README.md`](../../examples/topic-labs/01-agent-swarms/README.md). Its [`scenario.json`](../../examples/topic-labs/01-agent-swarms/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab agent-swarms --output-dir reports/topic-labs/agent-swarms
```

Primary references:
- [1](https://openai.github.io/openai-agents-python/multi_agent/)
- [2](https://docs.langchain.com/oss/python/langgraph/overview)
- [3](https://www.anthropic.com/research/building-effective-agents)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
