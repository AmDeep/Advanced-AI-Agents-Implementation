# T09. Agent evaluation and trajectory grading

## Why this pattern exists

Evaluate both end outcomes and the trajectory: tool choice, argument validity, policy compliance, observation grounding, failures and terminal acceptance evidence.

## End-to-end workflow

1. Create versioned evaluation cases with explicit expected state and category.
2. Run the agent with trace capture for every model/tool/handoff event.
3. Score final outcome using executable assertions or state diff.
4. Grade trajectory structure separately from answer quality.
5. Report category, severity, latency, token/cost, tool failure and pass@k metrics.
6. Add every discovered failure as a regression case.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Create versioned evaluation cases with explicit expected state a]
  S1 --> S2[Run the agent with trace capture for every model/tool/handoff ev]
  S2 --> S3[Score final outcome using executable assertions or state diff.]
  S3 --> S4[Grade trajectory structure separately from answer quality.]
  S4 --> S5[Report category, severity, latency, token/cost, tool failure and]
  S5 --> S6[Add every discovered failure as a regression case.]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/evaluation.py`
- `src/agentlab/trajectory_audit.py`
- `src/agentlab/grading.py`

## Regression tests

- `tests/test_trajectory_audit.py`
- `tests/test_deep_grading_and_data_quality.py`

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
| `trajectory_grade.passed` | `true` | `""` |
| `trajectory_grade.steps` | `gte` | `2` |

## Failure modes

- Final-answer-only metrics hide unsafe trajectories.
- A trace can be structurally valid but semantically wrong.
- Tiny synthetic sets do not support general performance claims.

## Controls and operating guidance

- Version datasets and scorers.
- Use environment state as ground truth for tool tasks.
- Review sampled failures and publish uncertainty/denominators.

## Primary references

- https://inspect.aisi.org.uk/
- https://arxiv.org/abs/2308.03688
- https://arxiv.org/abs/2406.12045
- https://github.com/OpenHands/benchmarks

## Run

From the repository root:

```bash
python -m agentlab topic-lab agent-evals-trajectories --output-dir reports/topic-labs/agent-evals-trajectories
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Local fixtures are not external benchmark scores; report task versions, seeds, tools, denominators, confidence intervals and failure categories.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
