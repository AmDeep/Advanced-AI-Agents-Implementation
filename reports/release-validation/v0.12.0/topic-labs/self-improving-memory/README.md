# Self-improving memory and distillation — execution evidence

- **Status:** passed
- **Run ID:** `a8c9bf95-c759-476b-a1fe-266b934d61ea`
- **Topic:** `T16`
- **Reference demo:** `memory-distillation`
- **Runtime:** 22.092 ms
- **Acceptance:** 2/2

## Objective

Extract repeated episodes into provenance-linked memory candidates, require review before promotion, and keep semantic facts separate from raw logs.

## End-to-end flow

1. Capture raw episodes with timestamps, source IDs and scope.
2. Normalize and cluster repeated patterns.
3. Estimate recurrence/confidence and retain source references.
4. Create a reviewable memory candidate.
5. Approve, reject or edit the candidate before promotion.
6. Retrieve approved memories by scope and monitor staleness/conflicts.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `requires_review` | `true` | `true` | `true` | PASS |
| `distilled_facts` | `len_gte` | `1` | `1` | PASS |

## Implementation map

- `src/agentlab/distillation.py`
- `src/agentlab/memory.py`

## Regression tests

- `tests/test_memory_reliability.py`

## Failure modes and controls

- Failure: Repeated falsehoods can be distilled into a persistent misconception.
- Failure: Cross-user memory can leak information.
- Failure: A candidate is treated as approved merely because it recurs.
- Control: Keep source-level provenance and review status.
- Control: Use expiry, conflict resolution and deletion workflows.
- Control: Do not autonomously promote shared memory without an explicit policy.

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

Memory candidates require provenance, conflict resolution, scope, deletion propagation and human review; repetition is not truth.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
