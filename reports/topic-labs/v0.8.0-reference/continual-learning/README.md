# Continual learning for agents — execution evidence

- **Status:** passed
- **Run ID:** `8db2dee7-566a-4626-aa27-aee99c1c8a8e`
- **Topic:** `T11`
- **Reference demo:** `continual-learning`
- **Runtime:** 0.202 ms
- **Acceptance:** 2/2

## Objective

Introduce new tasks over time, preserve a bounded replay buffer, measure retention on prior tasks and detect forgetting instead of reporting only new-task performance.

## End-to-end flow

1. Create a baseline task suite and record initial skill state.
2. Learn sequential tasks and maintain bounded rehearsal examples.
3. Evaluate both new-task acquisition and previous-task retention.
4. Report forgotten tasks and replay coverage.
5. Separate in-context memory updates from actual parameter updates.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `retention` | `eq` | `1.0` | `1.0` | PASS |
| `reference_tasks` | `gte` | `2` | `2` | PASS |

## Implementation map

- `src/agentlab/learning.py`

## Regression tests

- `tests/test_safety_learning.py`

## Failure modes and controls

- Failure: New skill acquisition can overwrite prior behavior.
- Failure: Replay buffers can retain stale or sensitive data.
- Failure: Memory accumulation is mislabeled as weight-level continual learning.
- Control: Report average accuracy, backward transfer/forgetting and task order.
- Control: Version memory and allow user deletion.
- Control: Distinguish retrieval augmentation, adapter updates and full model training.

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

The replay buffer demonstrates retention bookkeeping, not neural continual learning; measure transfer, forgetting and data governance in realistic tasks.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
