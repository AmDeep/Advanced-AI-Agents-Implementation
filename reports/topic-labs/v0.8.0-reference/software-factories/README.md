# Software factories and dark factories — execution evidence

- **Status:** passed
- **Run ID:** `2160fde5-2edd-4e15-a199-457d87472d3d`
- **Topic:** `T12`
- **Reference demo:** `software-factory`
- **Runtime:** 10.686 ms
- **Acceptance:** 3/3

## Objective

Turn an approved specification into a multi-file artifact, compile and test it in an isolated workspace, enforce acceptance gates and publish a checksummed build manifest.

## End-to-end flow

1. Ingest issue/brief and repository constraints.
2. Create plan and dependency-aware task list.
3. Generate source, tests and documentation as a patch set.
4. Run static checks, formatting, type checks, unit/integration tests and security scans.
5. Run acceptance tests against a clean checkout.
6. Require a release gate and produce artifact provenance.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `accepted` | `true` | `true` | `true` | PASS |
| `compile_ok` | `true` | `true` | `true` | PASS |
| `execution_ok` | `true` | `true` | `true` | PASS |

## Implementation map

- `src/agentlab/factory.py`
- `src/agentlab/pipeline.py`

## Regression tests

- `tests/test_factory_project.py`
- `tests/test_pipeline.py`

## Failure modes and controls

- Failure: Agents may alter tests to make a patch pass.
- Failure: Generated code may leak secrets or include unsafe dependencies.
- Failure: A green local run may not reproduce on clean CI.
- Control: Protect test policy and critical files.
- Control: Run in an ephemeral workspace and pin dependencies.
- Control: Require independent review and signed artifacts for production release.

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

Generated code runs only inside the declared local validation harness; promotion requires review, dependency checks and isolated execution.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
