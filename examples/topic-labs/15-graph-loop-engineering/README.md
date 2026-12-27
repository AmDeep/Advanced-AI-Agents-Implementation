# T15. Graph and loop engineering

## Why this pattern exists

Model an agent workflow as explicit nodes, guarded edges and bounded feedback loops with measurable termination and error states.

## End-to-end workflow

1. Define typed workflow state and node responsibilities.
2. Connect nodes with explicit guarded edges.
3. Use conditional routes for retry, review, escalation and completion.
4. Define termination criteria and a maximum step count.
5. Trace every node visit and state update.
6. Test no-path, node failure, infinite-loop and exhausted-budget cases.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Define typed workflow state and node responsibilities.]
  S1 --> S2[Connect nodes with explicit guarded edges.]
  S2 --> S3[Use conditional routes for retry, review, escalation and complet]
  S3 --> S4[Define termination criteria and a maximum step count.]
  S4 --> S5[Trace every node visit and state update.]
  S5 --> S6[Test no-path, node failure, infinite-loop and exhausted-budget c]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/graph.py`

## Regression tests

- `tests/test_factory_graph_context.py`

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
| `terminated` | `true` | `""` |
| `steps` | `lte` | `10` |

## Failure modes

- Cycles can run forever without a stop condition.
- Parallel branches can race on shared state.
- A guard may inspect stale or partial state.

## Controls and operating guidance

- Use typed state and deterministic reducers.
- Set per-node and whole-run budgets.
- Persist checkpoints before long-running or irreversible work.

## Primary references

- https://docs.langchain.com/oss/python/langgraph/overview
- https://docs.langchain.com/oss/python/langgraph/persistence
- https://docs.temporal.io/design-patterns

## Run

From the repository root:

```bash
python -m agentlab topic-lab graph-loop-engineering --output-dir reports/topic-labs/graph-loop-engineering
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The graph runner bounds cycles and steps; production engines additionally need durable checkpoints, cancellation, concurrency and typed state merges.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
