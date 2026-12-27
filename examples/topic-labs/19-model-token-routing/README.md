# T19. Model and token routing

## Why this pattern exists

Route a reasoning task to a compatible provider/model by capability, context capacity, estimated token usage and a hard cost ceiling.

## End-to-end workflow

1. Classify task capability and risk.
2. Estimate input/output tokens and reserve context headroom.
3. Filter providers by capabilities, availability, context window and policy.
4. Estimate cost against the configured ceiling.
5. Select by explicit strategy, then apply bounded retries/fallbacks.
6. Record the selected model, route reason, cost estimate and actual usage.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Classify task capability and risk.]
  S1 --> S2[Estimate input/output tokens and reserve context headroom.]
  S2 --> S3[Filter providers by capabilities, availability, context window a]
  S3 --> S4[Estimate cost against the configured ceiling.]
  S4 --> S5[Select by explicit strategy, then apply bounded retries/fallback]
  S5 --> S6[Record the selected model, route reason, cost estimate and actua]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/routing.py`
- `src/agentlab/runtime.py`

## Regression tests

- `tests/test_runtime.py`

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
| `route.selected_model` | `eq` | `"reasoner"` |
| `route.estimated_cost_usd` | `lte` | `0.01` |

## Failure modes

- Capability routing is wrong if task classification is wrong.
- Input/output prices change and provider tokenizers differ.
- Fallback can silently change data residency or safety characteristics.

## Controls and operating guidance

- Use live price/config metadata and native tokenizers.
- Preserve policy, region and data-handling constraints across fallbacks.
- Track cost, latency, quality, failures and budget overruns by route.

## Primary references

- https://docs.litellm.ai/docs/router/learn/concepts
- https://docs.vllm.ai/
- https://developers.openai.com/api/docs/guides/agents/sdk

## Run

From the repository root:

```bash
python -m agentlab topic-lab model-token-routing --output-dir reports/topic-labs/model-token-routing
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Prices and model capabilities are fixture metadata; production routing requires fresh provider metadata, quota handling and actual usage reconciliation.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
