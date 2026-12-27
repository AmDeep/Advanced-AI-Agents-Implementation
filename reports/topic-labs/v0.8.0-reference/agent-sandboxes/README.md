# Agent execution sandboxes — execution evidence

- **Status:** passed
- **Run ID:** `177df594-e712-4273-804b-2292f368b60b`
- **Topic:** `T07`
- **Reference demo:** `sandbox`
- **Runtime:** 321.969 ms
- **Acceptance:** 2/2

## Objective

Execute a controlled code sample in a temporary workspace, enforce time/output/resource budgets, test timeout behavior, and document the boundary between a process harness and hardened isolation.

## End-to-end flow

1. Create a per-task ephemeral workspace.
2. Pass only declared files and environment values.
3. Execute in a child process with explicit timeout and output ceilings.
4. Capture exit status, stdout/stderr, timeout and resource-limit metadata.
5. Destroy the workspace and verify cleanup.
6. For untrusted workloads, delegate to a hardened VM/container sandbox with network and syscall policy.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `normal_run.returncode` | `eq` | `0` | `0` | PASS |
| `timeout_enforced` | `true` | `true` | `true` | PASS |

## Implementation map

- `src/agentlab/sandbox.py`

## Regression tests

- `tests/test_runtime_sandbox_cua.py`

## Failure modes and controls

- Failure: A subprocess is not a security boundary.
- Failure: Network access, inherited credentials or host mounts can expose the host.
- Failure: Output flooding and process trees can exhaust resources.
- Control: Use Firecracker microVMs, gVisor or a sandbox service for hostile code.
- Control: Apply egress allowlists, non-root identity, read-only mounts and quotas.
- Control: Test escape, denial-of-service and cleanup scenarios independently.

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

Subprocess controls are best-effort and are not a hostile-code isolation boundary; use hardened microVMs or equivalent isolation for untrusted code.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
