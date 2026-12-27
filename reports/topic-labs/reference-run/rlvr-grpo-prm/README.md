# RLVR, GRPO and process reward models — execution evidence

- **Status:** passed
- **Run ID:** `c12afa2f-937b-4151-b466-d81657aca82f`
- **Topic:** `T10`
- **Reference demo:** `grpo`
- **Runtime:** 0.347 ms
- **Acceptance:** 3/3

## Objective

Use verifiable rewards for a toy categorical policy update, compare rollouts within a group, inspect intermediate-step reward scores, and report the strict boundary between algorithmic illustration and model training.

## End-to-end flow

1. Define tasks with executable answer verification.
2. Sample a group of rollouts per prompt.
3. Compute group-relative advantages from rewards.
4. Apply a clipped policy-ratio objective and reference-policy KL control in the toy parameterization.
5. Score intermediate steps with a transparent PRM heuristic and calibration labels.
6. Track reward, KL, clipping, policy entropy and failure categories.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `correct_action_probability_increased` | `true` | `true` | `true` | PASS |
| `training_steps` | `gte` | `1` | `12` | PASS |
| `process_reward_score` | `gte` | `0.5` | `0.62` | PASS |

## Implementation map

- `src/agentlab/learning.py`

## Regression tests

- `tests/test_benchmark_learning.py`
- `tests/test_safety_learning.py`

## Failure modes and controls

- Failure: Heuristic step rewards are not learned PRMs.
- Failure: Reward hacking can optimize a proxy instead of task success.
- Failure: Small categorical updates do not reproduce token-level distributed GRPO.
- Control: Use held-out verifier tests and adversarial reward-hacking cases.
- Control: Track reward-model precision/recall and false-positive costs.
- Control: Use a framework such as TRL or verl for actual neural model post-training.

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

The trainer is a synthetic categorical-policy demonstration; it does not train neural network weights or reproduce large-model RLVR.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
