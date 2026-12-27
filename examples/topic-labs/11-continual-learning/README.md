# T11. Continual learning for agents

## Why this pattern exists

Introduce new tasks over time, preserve a bounded replay buffer, measure retention on prior tasks and detect forgetting instead of reporting only new-task performance.

## End-to-end workflow

1. Create a baseline task suite and record initial skill state.
2. Learn sequential tasks and maintain bounded rehearsal examples.
3. Evaluate both new-task acquisition and previous-task retention.
4. Report forgotten tasks and replay coverage.
5. Separate in-context memory updates from actual parameter updates.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Create a baseline task suite and record initial skill state.]
  S1 --> S2[Learn sequential tasks and maintain bounded rehearsal examples.]
  S2 --> S3[Evaluate both new-task acquisition and previous-task retention.]
  S3 --> S4[Report forgotten tasks and replay coverage.]
  S4 --> S5[Separate in-context memory updates from actual parameter updates]
  S5 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/learning.py`

## Regression tests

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
| `retention` | `eq` | `1.0` |
| `reference_tasks` | `gte` | `2` |

## Failure modes

- New skill acquisition can overwrite prior behavior.
- Replay buffers can retain stale or sensitive data.
- Memory accumulation is mislabeled as weight-level continual learning.

## Controls and operating guidance

- Report average accuracy, backward transfer/forgetting and task order.
- Version memory and allow user deletion.
- Distinguish retrieval augmentation, adapter updates and full model training.

## Primary references

- https://voyager.minedojo.org/
- https://arxiv.org/abs/2303.11366
- https://arxiv.org/abs/2310.08560

## Run

From the repository root:

```bash
python -m agentlab topic-lab continual-learning --output-dir reports/topic-labs/continual-learning
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The replay buffer demonstrates retention bookkeeping, not neural continual learning; measure transfer, forgetting and data governance in realistic tasks.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
