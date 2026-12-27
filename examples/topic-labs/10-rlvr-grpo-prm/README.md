# T10. RLVR, GRPO and process reward models

## Why this pattern exists

Use verifiable rewards for a toy categorical policy update, compare rollouts within a group, inspect intermediate-step reward scores, and report the strict boundary between algorithmic illustration and model training.

## End-to-end workflow

1. Define tasks with executable answer verification.
2. Sample a group of rollouts per prompt.
3. Compute group-relative advantages from rewards.
4. Apply a clipped policy-ratio objective and reference-policy KL control in the toy parameterization.
5. Score intermediate steps with a transparent PRM heuristic and calibration labels.
6. Track reward, KL, clipping, policy entropy and failure categories.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Define tasks with executable answer verification.]
  S1 --> S2[Sample a group of rollouts per prompt.]
  S2 --> S3[Compute group-relative advantages from rewards.]
  S3 --> S4[Apply a clipped policy-ratio objective and reference-policy KL c]
  S4 --> S5[Score intermediate steps with a transparent PRM heuristic and ca]
  S5 --> S6[Track reward, KL, clipping, policy entropy and failure categorie]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/learning.py`

## Regression tests

- `tests/test_benchmark_learning.py`
- `tests/test_safety_learning.py`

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
| `correct_action_probability_increased` | `true` | `""` |
| `training_steps` | `gte` | `1` |
| `process_reward_score` | `gte` | `0.5` |

## Failure modes

- Heuristic step rewards are not learned PRMs.
- Reward hacking can optimize a proxy instead of task success.
- Small categorical updates do not reproduce token-level distributed GRPO.

## Controls and operating guidance

- Use held-out verifier tests and adversarial reward-hacking cases.
- Track reward-model precision/recall and false-positive costs.
- Use a framework such as TRL or verl for actual neural model post-training.

## Primary references

- https://arxiv.org/abs/2402.03300
- https://arxiv.org/abs/2503.14476
- https://github.com/BytedTsinghua-SIA/DAPO
- https://github.com/verl-project/verl
- https://huggingface.co/docs/trl/main/grpo_trainer
- https://arxiv.org/abs/2305.20050

## Run

From the repository root:

```bash
python -m agentlab topic-lab rlvr-grpo-prm --output-dir reports/topic-labs/rlvr-grpo-prm
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The trainer is a synthetic categorical-policy demonstration; it does not train neural network weights or reproduce large-model RLVR.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
