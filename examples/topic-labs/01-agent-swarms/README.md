# T01. Agent swarms and delegation

## Why this pattern exists

Decompose one outcome into bounded specialist work, run the independent tasks concurrently, then aggregate in stable task order.

## End-to-end workflow

1. Define the objective, task contracts, roles and shared constraints.
2. Route each task to one specialist; reject unknown roles and duplicate task identifiers.
3. Run independent work in a bounded worker pool.
4. Collect completion/error outcomes in original task order.
5. Aggregate only after checking task coverage and specialist success.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Define the objective, task contracts, roles and shared constrain]
  S1 --> S2[Route each task to one specialist; reject unknown roles and dupl]
  S2 --> S3[Run independent work in a bounded worker pool.]
  S3 --> S4[Collect completion/error outcomes in original task order.]
  S4 --> S5[Aggregate only after checking task coverage and specialist succe]
  S5 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/orchestration.py`

## Regression tests

- `tests/test_memory_orchestration.py`

## Inputs and outputs

The deterministic reference demo constructs its own small fixture so the lab runs offline with no credentials. The exact scenario and acceptance criteria are stored in `scenario.json`. Each execution writes:

- `scenario.json` — immutable copy of the scenario used.
- `workflow.json` — ordered flow, code/test anchors, failure modes and evidence boundary.
- `run.json` and `result.json` — run identity and full demo result.
- `acceptance.json` — expected/actual values for every acceptance criterion.
- `events.jsonl` — ordered lifecycle events; not a provider/model trace.
- `metrics.json` — runtime and acceptance metrics.
- `artifact_manifest.json` — SHA-256 checksums for all other artifacts.

## Acceptance contract

| Result path | Operator | Expected value |
|---|---|---|
| `task_count` | `eq` | `3` |
| `successful` | `eq` | `3` |

## Failure modes

- Unbounded fan-out can multiply cost and side effects.
- A manager can hide a failed specialist by returning a partial answer.
- Role overlap and unclear task ownership create contradictory outputs.

## Controls and operating guidance

- Require unique task IDs and specialist role ownership.
- Bound concurrency and total tasks.
- Treat partial failure as an explicit outcome; do not silently accept it.

## Primary references

- https://openai.github.io/openai-agents-python/multi_agent/
- https://docs.langchain.com/oss/python/langgraph/overview
- https://www.anthropic.com/research/building-effective-agents

## Run

From the repository root:

```bash
python -m agentlab topic-lab agent-swarms --output-dir reports/topic-labs/agent-swarms
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Delegation is bounded by role ownership and worker limits; deterministic data tools remain the source of truth.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
