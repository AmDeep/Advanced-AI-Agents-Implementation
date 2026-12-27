# Persistent agents and cross-session memory — execution evidence

- **Status:** passed
- **Run ID:** `729f88df-228f-4de0-8949-bc2ae337673e`
- **Topic:** `T02`
- **Reference demo:** `persistent-agents`
- **Runtime:** 18.074 ms
- **Acceptance:** 3/3

## Objective

Persist episodic run information, reopen the store in a later process, retrieve only the correct thread/session scope, and treat recalled content as untrusted context.

## End-to-end flow

1. Capture an episode with session and agent provenance.
2. Commit it to durable storage.
3. Close and reopen the storage layer to simulate process restart.
4. Retrieve only memory in the requested session scope.
5. Inject retrieved facts as untrusted context and keep policy in the system layer.
6. Record what was recalled so it can be audited.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `reopened_store` | `true` | `true` | `true` | PASS |
| `records_recovered` | `gte` | `1` | `4` | PASS |
| `remembered_rule_in_prompt` | `true` | `true` | `true` | PASS |

## Implementation map

- `src/agentlab/memory.py`

## Regression tests

- `tests/test_memory_orchestration.py`
- `tests/test_memory_reliability.py`

## Failure modes and controls

- Failure: Cross-tenant retrieval leaks private information.
- Failure: Stale or malicious memory is treated as policy.
- Failure: A store is mistaken for a workflow checkpoint or event log.
- Control: Separate thread checkpoint state from cross-session semantic memory.
- Control: Scope every record by tenant, agent and session in production.
- Control: Use provenance, expiry, deletion and review controls for durable memory.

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

Thread checkpoints and cross-session semantic memory are distinct concerns; historical memory is treated as untrusted context.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
