# Graders and meta-verification — execution evidence

- **Status:** passed
- **Run ID:** `dd3c23d8-0d92-4958-87ed-b65311d7aa5c`
- **Topic:** `T04`
- **Reference demo:** `graders`
- **Runtime:** 0.329 ms
- **Acceptance:** 4/4

## Objective

Score a candidate with transparent rubric checks, then independently audit the grader against labelled calibration cases and inspect its confusion matrix.

## End-to-end flow

1. Define rubric dimensions and explicit pass thresholds.
2. Build a human-labelled calibration set with both positive and negative examples.
3. Run deterministic checks and calculate confusion matrix, precision, recall, specificity and F1.
4. Reject or revise a grader that misses its calibration thresholds.
5. Re-run calibration on held-out and adversarially phrased examples before deployment.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `meta_audit.reliable` | `false` | `false` | `false` | PASS |
| `meta_audit.confusion_matrix.false_positive` | `eq` | `3` | `3` | PASS |
| `deployment_decision` | `eq` | `"reject"` | `"reject"` | PASS |
| `meta_audit.accuracy` | `lte` | `0.7` | `0.666667` | PASS |

## Implementation map

- `src/agentlab/grading.py`

## Regression tests

- `tests/test_deep_grading_and_data_quality.py`
- `tests/test_verification_grading.py`

## Failure modes and controls

- Failure: Keyword match is not semantic correctness.
- Failure: High accuracy can hide false positives on imbalanced sets.
- Failure: A model grader can agree with itself while being systematically wrong.
- Control: Use executable assertions for objective facts.
- Control: Keep human-labelled calibration and holdout sets separate.
- Control: Track grader version, threshold, prompt, examples and drift.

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

The same nine-case labelled calibration fixture is used by the CLI and topic lab. The expected result is a rejected lexical grader (three false positives); this demonstrates failure detection, not a reliable semantic grader.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
