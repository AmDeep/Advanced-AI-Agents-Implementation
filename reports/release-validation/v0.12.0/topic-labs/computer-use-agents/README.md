# Computer-use agents (CUA) — execution evidence

- **Status:** passed
- **Run ID:** `54c0fb9a-9276-49eb-895d-2fbb9b6244b7`
- **Topic:** `T05`
- **Reference demo:** `cua`
- **Runtime:** 0.242 ms
- **Acceptance:** 3/3

## Objective

Operate a mock desktop through observe-plan-act-observe, validate every action schema, verify visible postconditions, and stop when a control is absent or the action budget is exhausted.

## End-to-end flow

1. Observe the current screen and allowed controls.
2. Select an action only from the registered action vocabulary.
3. Validate target and arguments before dispatch.
4. Apply step and action budgets plus idempotency keys.
5. Observe again and verify the requested state transition.
6. Stop on unexpected page state, missing control or failed verification.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `success` | `true` | `true` | `true` | PASS |
| `steps_in_trace` | `gte` | `4` | `4` | PASS |
| `final_title` | `eq` | `"Report Preview"` | `"Report Preview"` | PASS |

## Implementation map

- `src/agentlab/cua.py`

## Regression tests

- `tests/test_runtime_sandbox_cua.py`

## Failure modes and controls

- Failure: Screenshots and page text are untrusted content.
- Failure: Blind retries can submit duplicate transactions.
- Failure: Model-generated coordinates or targets can escape intended scope.
- Control: Use isolated browser/VM accounts with least privilege.
- Control: Require human approval for sensitive or irreversible side effects.
- Control: Bind the approval to the exact action, target and arguments.
- Control: Keep screenshot, action, observation and verification evidence.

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

The implementation uses a mock desktop. Real CUA requires a dedicated session, bounded permissions, action-bound approvals and cleanup.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
