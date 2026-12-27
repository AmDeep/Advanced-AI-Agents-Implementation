# Graph and loop engineering — execution evidence

- **Status:** passed
- **Run ID:** `472223e4-3387-4423-9c59-669bb0912891`
- **Topic:** `T15`
- **Reference demo:** `graph-loops`
- **Runtime:** 0.129 ms
- **Acceptance:** 2/2

## Objective

Model an agent workflow as explicit nodes, guarded edges and bounded feedback loops with measurable termination and error states.

## End-to-end flow

1. Define typed workflow state and node responsibilities.
2. Connect nodes with explicit guarded edges.
3. Use conditional routes for retry, review, escalation and completion.
4. Define termination criteria and a maximum step count.
5. Trace every node visit and state update.
6. Test no-path, node failure, infinite-loop and exhausted-budget cases.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `terminated` | `true` | `true` | `true` | PASS |
| `steps` | `lte` | `10` | `5` | PASS |

## Implementation map

- `src/agentlab/graph.py`

## Regression tests

- `tests/test_factory_graph_context.py`

## Failure modes and controls

- Failure: Cycles can run forever without a stop condition.
- Failure: Parallel branches can race on shared state.
- Failure: A guard may inspect stale or partial state.
- Control: Use typed state and deterministic reducers.
- Control: Set per-node and whole-run budgets.
- Control: Persist checkpoints before long-running or irreversible work.

## Artifacts

- `scenario.json`: exact input scenario and acceptance contract.
- `workflow.json`: ordered process contract, code/test anchors and execution boundary.
- `run.json`: run metadata and evidence boundary.
- `result.json`: complete deterministic reference-demo output.
- `acceptance.json`: expected/actual acceptance values.
- `events.jsonl`: ordered lifecycle events, including the recorded workflow contract (not a provider/model token trace).
- `metrics.json`: runtime and acceptance metrics.
- `README.md`: this human-readable run report.
- `artifact_manifest.json`: SHA-256 and byte length for the other artifacts.

## Runtime and evidence boundary

The graph runner bounds cycles and steps; production engines additionally need durable checkpoints, cancellation, concurrency and typed state merges.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
