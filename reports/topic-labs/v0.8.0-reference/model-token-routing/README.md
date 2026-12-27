# Model and token routing — execution evidence

- **Status:** passed
- **Run ID:** `32d8435c-f3a5-4e6c-99a0-a0adf594c3a4`
- **Topic:** `T19`
- **Reference demo:** `model-routing`
- **Runtime:** 0.176 ms
- **Acceptance:** 2/2

## Objective

Route a reasoning task to a compatible provider/model by capability, context capacity, estimated token usage and a hard cost ceiling.

## End-to-end flow

1. Classify task capability and risk.
2. Estimate input/output tokens and reserve context headroom.
3. Filter providers by capabilities, availability, context window and policy.
4. Estimate cost against the configured ceiling.
5. Select by explicit strategy, then apply bounded retries/fallbacks.
6. Record the selected model, route reason, cost estimate and actual usage.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `route.selected_model` | `eq` | `"reasoner"` | `"reasoner"` | PASS |
| `route.estimated_cost_usd` | `lte` | `0.01` | `5.3e-05` | PASS |

## Implementation map

- `src/agentlab/routing.py`
- `src/agentlab/runtime.py`

## Regression tests

- `tests/test_runtime.py`

## Failure modes and controls

- Failure: Capability routing is wrong if task classification is wrong.
- Failure: Input/output prices change and provider tokenizers differ.
- Failure: Fallback can silently change data residency or safety characteristics.
- Control: Use live price/config metadata and native tokenizers.
- Control: Preserve policy, region and data-handling constraints across fallbacks.
- Control: Track cost, latency, quality, failures and budget overruns by route.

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

Prices and model capabilities are fixture metadata; production routing requires fresh provider metadata, quota handling and actual usage reconciliation.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
