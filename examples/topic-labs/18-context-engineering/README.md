# T18. Context engineering and compaction

## Why this pattern exists

Assemble the smallest relevant context under an explicit token budget, preserve protected invariants, and account for all omitted content.

## End-to-end workflow

1. Classify context into goal, policy, evidence, current state, task notes and history.
2. Assign priority, scope, provenance and protected status.
3. Estimate the fully rendered prompt cost, including metadata and separators.
4. Pack complete items within budget and never silently truncate protected items.
5. Record included/omitted IDs and remaining capacity.
6. Rehydrate from durable notes and tools when omitted information becomes relevant.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Classify context into goal, policy, evidence, current state, tas]
  S1 --> S2[Assign priority, scope, provenance and protected status.]
  S2 --> S3[Estimate the fully rendered prompt cost, including metadata and ]
  S3 --> S4[Pack complete items within budget and never silently truncate pr]
  S4 --> S5[Record included/omitted IDs and remaining capacity.]
  S5 --> S6[Rehydrate from durable notes and tools when omitted information ]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/context.py`

## Regression tests

- `tests/test_factory_graph_context.py`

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
| `protected_preserved` | `true` | `""` |
| `estimated_tokens` | `lte` | `50` |

## Failure modes

- Compaction can discard a critical constraint.
- Stale summaries can be mistaken for source evidence.
- Token estimates differ by tokenizer/model.

## Controls and operating guidance

- Use provider tokenizer when available and maintain safety margin.
- Preserve source references and uncertainty in summaries.
- Test task success across compaction boundaries and multi-session resets.

## Primary references

- https://www.anthropic.com/research/effective-context-engineering-for-ai-agents
- https://developers.openai.com/api/reference/resources/responses/methods/compact
- https://arxiv.org/abs/2307.03172

## Run

From the repository root:

```bash
python -m agentlab topic-lab context-engineering --output-dir reports/topic-labs/context-engineering
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Token counts are estimates unless a provider tokenizer is configured; compaction must preserve policy, citations, uncertainty and current state.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
