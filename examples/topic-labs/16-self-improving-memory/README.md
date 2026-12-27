# T16. Self-improving memory and distillation

## Why this pattern exists

Extract repeated episodes into provenance-linked memory candidates, require review before promotion, and keep semantic facts separate from raw logs.

## End-to-end workflow

1. Capture raw episodes with timestamps, source IDs and scope.
2. Normalize and cluster repeated patterns.
3. Estimate recurrence/confidence and retain source references.
4. Create a reviewable memory candidate.
5. Approve, reject or edit the candidate before promotion.
6. Retrieve approved memories by scope and monitor staleness/conflicts.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Capture raw episodes with timestamps, source IDs and scope.]
  S1 --> S2[Normalize and cluster repeated patterns.]
  S2 --> S3[Estimate recurrence/confidence and retain source references.]
  S3 --> S4[Create a reviewable memory candidate.]
  S4 --> S5[Approve, reject or edit the candidate before promotion.]
  S5 --> S6[Retrieve approved memories by scope and monitor staleness/confli]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/distillation.py`
- `src/agentlab/memory.py`

## Regression tests

- `tests/test_memory_reliability.py`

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
| `requires_review` | `true` | `""` |
| `distilled_facts` | `len_gte` | `1` |

## Failure modes

- Repeated falsehoods can be distilled into a persistent misconception.
- Cross-user memory can leak information.
- A candidate is treated as approved merely because it recurs.

## Controls and operating guidance

- Keep source-level provenance and review status.
- Use expiry, conflict resolution and deletion workflows.
- Do not autonomously promote shared memory without an explicit policy.

## Primary references

- https://docs.letta.com/configuration/memory
- https://github.com/mem0ai/mem0
- https://github.com/getzep/graphiti
- https://arxiv.org/abs/2304.03442

## Run

From the repository root:

```bash
python -m agentlab topic-lab self-improving-memory --output-dir reports/topic-labs/self-improving-memory
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Memory candidates require provenance, conflict resolution, scope, deletion propagation and human review; repetition is not truth.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
