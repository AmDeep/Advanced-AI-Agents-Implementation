# Harness engineering — execution evidence

- **Status:** passed
- **Run ID:** `b4636c9a-ba99-4748-b330-f8a3a88231eb`
- **Topic:** `T13`
- **Reference demo:** `harness`
- **Runtime:** 0.143 ms
- **Acceptance:** 2/2

## Objective

Run an agent through a controlled harness that owns budgets, context assembly, tool mediation, observability, stop conditions and reproducibility.

## End-to-end flow

1. Load repository and task context progressively.
2. Validate the request and assign model/tool budgets.
3. Call the model through a provider interface.
4. Validate and authorize every tool action immediately before side effects.
5. Record structured traces, token usage, latency and policy decisions.
6. Stop on budget exhaustion and preserve a reproducible run record.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `tokens_spent` | `gte` | `1` | `48` | PASS |
| `trace` | `len_gte` | `2` | `2` | PASS |

## Implementation map

- `src/agentlab/harness.py`
- `src/agentlab/tools.py`
- `src/agentlab/observability.py`

## Regression tests

- `tests/test_tools_observability.py`

## Failure modes and controls

- Failure: Prompt-only rules are not an enforcement boundary.
- Failure: Tool results can include prompt injection.
- Failure: Observability can leak secrets or personal data.
- Control: Move critical controls into code.
- Control: Redact telemetry and limit retention.
- Control: Give agents repository maps and discoverable docs, not one giant instruction blob.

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

The harness is a reference implementation of explicit tool contracts, traces and budget tracking, not an autonomous production coding platform.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
