# Agent evaluation and trajectory grading — execution evidence

- **Status:** passed
- **Run ID:** `5b4ef566-9c8e-4438-aac3-ebff77b95acc`
- **Topic:** `T09`
- **Reference demo:** `trajectory-grading`
- **Runtime:** 0.304 ms
- **Acceptance:** 5/5

## Objective

Evaluate agent tasks using repeatable cases, structural trajectory checks, exact terminal environment-state assertions, and pass@k reporting rather than relying on final-answer string matching alone.

## End-to-end flow

1. Version task instructions, fixtures, category/severity labels and exact success conditions.
2. Execute the agent/system and capture tool calls, observations, intermediate state and final state.
3. Score final text only for dimensions where text evidence is appropriate.
4. Assert terminal environment state and side-effect counts for transactional or tool-using tasks.
5. Audit trajectory ordering, tool allowlists, approval decisions, memory writes and completion evidence.
6. Repeat trials under a declared sampling protocol and report pass@k, latency and category-level results.
7. Keep failure traces and rejected runs in the evidence bundle; do not discard negative examples.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `trajectory_grade.passed` | `true` | `true` | `true` | PASS |
| `trajectory_grade.steps` | `gte` | `2` | `2` | PASS |
| `environment_eval.accuracy` | `eq` | `1.0` | `1.0` | PASS |
| `environment_eval.total` | `gte` | `2` | `2` | PASS |
| `pass_at_2_from_3` | `eq` | `1.0` | `1.0` | PASS |

## Implementation map

- `src/agentlab/evaluation.py`
- `src/agentlab/trajectory_audit.py`
- `src/agentlab/grading.py`

## Regression tests

- `tests/test_trajectory_audit.py`
- `tests/test_deep_grading_and_data_quality.py`

## Failure modes and controls

- Failure: Final-answer-only metrics hide unsafe trajectories.
- Failure: A trace can be structurally valid but semantically wrong.
- Failure: Tiny synthetic sets do not support general performance claims.
- Control: Version datasets and scorers.
- Control: Use environment state as ground truth for tool tasks.
- Control: Review sampled failures and publish uncertainty/denominators.
- Control: Compare terminal state in the environment/database, not solely the agent statement.
- Control: Report denominators, uncertainty, pass@k assumptions, category and severity slices.
- Control: Separate calibration tasks from held-out benchmark tasks and pin tool/environment versions.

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

The demo combines substring smoke checks, exact fixture-state evaluation and structural trajectory grading. It does not execute tau-bench, Inspect AI, AgentBench or OpenHands benchmark tasks.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
