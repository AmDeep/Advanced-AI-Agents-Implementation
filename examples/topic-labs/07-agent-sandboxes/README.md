# T07. Agent execution sandboxes

## Why this pattern exists

Execute a controlled code sample in a temporary workspace, enforce time/output/resource budgets, test timeout behavior, and document the boundary between a process harness and hardened isolation.

## End-to-end workflow

1. Create a per-task ephemeral workspace.
2. Pass only declared files and environment values.
3. Execute in a child process with explicit timeout and output ceilings.
4. Capture exit status, stdout/stderr, timeout and resource-limit metadata.
5. Destroy the workspace and verify cleanup.
6. For untrusted workloads, delegate to a hardened VM/container sandbox with network and syscall policy.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Create a per-task ephemeral workspace.]
  S1 --> S2[Pass only declared files and environment values.]
  S2 --> S3[Execute in a child process with explicit timeout and output ceil]
  S3 --> S4[Capture exit status, stdout/stderr, timeout and resource-limit m]
  S4 --> S5[Destroy the workspace and verify cleanup.]
  S5 --> S6[For untrusted workloads, delegate to a hardened VM/container san]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/sandbox.py`

## Regression tests

- `tests/test_runtime_sandbox_cua.py`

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
| `normal_run.returncode` | `eq` | `0` |
| `timeout_enforced` | `true` | `""` |

## Failure modes

- A subprocess is not a security boundary.
- Network access, inherited credentials or host mounts can expose the host.
- Output flooding and process trees can exhaust resources.

## Controls and operating guidance

- Use Firecracker microVMs, gVisor or a sandbox service for hostile code.
- Apply egress allowlists, non-root identity, read-only mounts and quotas.
- Test escape, denial-of-service and cleanup scenarios independently.

## Primary references

- https://gvisor.dev/docs/architecture_guide/intro/
- https://github.com/firecracker-microvm/firecracker/blob/main/docs/design.md
- https://docs.e2b.dev/

## Run

From the repository root:

```bash
python -m agentlab topic-lab agent-sandboxes --output-dir reports/topic-labs/agent-sandboxes
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Subprocess controls are best-effort and are not a hostile-code isolation boundary; use hardened microVMs or equivalent isolation for untrusted code.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
