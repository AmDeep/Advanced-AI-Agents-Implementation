# 02. Persistent agents

![Executable workflow DAG](../figures/topics/persistent-agents.png)

[Open SVG](../figures/topics/persistent-agents.svg) · [Editable Graphviz source](../figures/topics/persistent-agents.dot)

## Problem
An agent that only exists for one model call cannot reliably continue long-running work, preserve reviewed facts, or resume across application restarts. Persistence must separate episodic records, responses, semantic candidates, and run metadata.

## Implementation
`PersistentMemory` stores timestamped records in SQLite with a session ID, record kind, JSON metadata, and content. It uses WAL mode, bounded busy waits, parameterized SQL, and explicit connection cleanup. `PersistentAgent` reloads a bounded set of recent records before a task and labels recalled content as historical context rather than trusted policy. `delete_session` provides a basic deletion operation.

The end-to-end example stores run-level episodes and a semantic candidate. Semantic candidates are not automatically promoted to trusted instructions; see the memory-distillation page.

## Run

```bash
python -m agentlab demo persistent-agents
```

Open the resulting JSON and check `reopened_store`, recovered record count, and the memory count used in the second run.

## Persistence contract
- Use opaque, non-identifying session identifiers.
- Keep data isolated by user/tenant boundary.
- Store source IDs and creation timestamps with derived facts.
- Apply an explicit TTL/retention policy.
- Support deletion and backup/restore procedures.
- Do not treat recalled model output as verified truth.

## Failure modes
Database contention is bounded by SQLite's busy timeout. JSON metadata must be serializable and rejects NaN. Missing or empty session IDs fail early. Connection scopes close handles deterministically. SQLite is single-host persistence; it is not a distributed memory service.

## Production extension
Introduce encryption at rest, per-tenant keys, role-based access, memory classification, TTL compaction, contradiction handling, embeddings/vector retrieval, provenance-aware ranking, data-subject deletion propagation, backup verification, and migration tests. Consider a managed transactional database for multi-host deployments.

## Research
- [Generative Agents (Park et al., 2023)](https://arxiv.org/abs/2304.03442) combines observation, memory, reflection, and planning.
- [MemGPT (Packer et al., 2023)](https://arxiv.org/abs/2310.08560) studies hierarchical memory/context management.
- [Reflexion (Shinn et al., 2023)](https://arxiv.org/abs/2303.11366) uses episodic verbal feedback to improve later attempts.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`02-persistent-agents/README.md`](../../examples/topic-labs/02-persistent-agents/README.md). Its [`scenario.json`](../../examples/topic-labs/02-persistent-agents/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab persistent-agents --output-dir reports/topic-labs/persistent-agents
```

Primary references:
- [1](https://docs.langchain.com/oss/python/langgraph/persistence)
- [2](https://docs.letta.com/configuration/memory)
- [3](https://arxiv.org/abs/2310.08560)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
