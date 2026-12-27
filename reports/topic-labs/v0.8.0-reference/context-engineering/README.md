# Context engineering and compaction — execution evidence

- **Status:** passed
- **Run ID:** `56395b1c-a04c-4fce-a377-557cadce47c7`
- **Topic:** `T18`
- **Reference demo:** `context-compaction`
- **Runtime:** 0.171 ms
- **Acceptance:** 2/2

## Objective

Assemble the smallest relevant context under an explicit token budget, preserve protected invariants, and account for all omitted content.

## End-to-end flow

1. Classify context into goal, policy, evidence, current state, task notes and history.
2. Assign priority, scope, provenance and protected status.
3. Estimate the fully rendered prompt cost, including metadata and separators.
4. Pack complete items within budget and never silently truncate protected items.
5. Record included/omitted IDs and remaining capacity.
6. Rehydrate from durable notes and tools when omitted information becomes relevant.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `protected_preserved` | `true` | `true` | `true` | PASS |
| `estimated_tokens` | `lte` | `50` | `47` | PASS |

## Implementation map

- `src/agentlab/context.py`

## Regression tests

- `tests/test_factory_graph_context.py`

## Failure modes and controls

- Failure: Compaction can discard a critical constraint.
- Failure: Stale summaries can be mistaken for source evidence.
- Failure: Token estimates differ by tokenizer/model.
- Control: Use provider tokenizer when available and maintain safety margin.
- Control: Preserve source references and uncertainty in summaries.
- Control: Test task success across compaction boundaries and multi-session resets.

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

Token counts are estimates unless a provider tokenizer is configured; compaction must preserve policy, citations, uncertainty and current state.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
