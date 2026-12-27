# Spec-driven and brief engineering — execution evidence

- **Status:** passed
- **Run ID:** `7bac74c9-76c7-4990-afa4-48ff8579ce12`
- **Topic:** `T14`
- **Reference demo:** `spec-driven`
- **Runtime:** 0.097 ms
- **Acceptance:** 2/2

## Objective

Validate a brief before implementation, convert it into acceptance criteria and ensure vague or incomplete inputs are rejected before work begins.

## End-to-end flow

1. Capture outcome, stakeholders, constraints, non-goals, risks and dependencies.
2. Make acceptance criteria measurable and uniquely identified.
3. Validate completeness and reject ambiguity.
4. Derive implementation plan and task breakdown.
5. Tie tests and deliverables back to each acceptance criterion.
6. Record changes to the brief and re-run affected checks.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `valid_brief_errors` | `len_eq` | `0` | `0` | PASS |
| `invalid_brief_errors` | `len_gte` | `1` | `3` | PASS |

## Implementation map

- `src/agentlab/specs.py`
- `src/agentlab/factory.py`

## Regression tests

- `tests/test_factory_graph_context.py`
- `tests/test_factory_project.py`

## Failure modes and controls

- Failure: Vague acceptance criteria allow untestable completion claims.
- Failure: Scope creep enters as unreviewed assumptions.
- Failure: A plan is mistaken for implementation evidence.
- Control: Keep spec, plan, task list and implementation separate.
- Control: Use traceability from requirement to test and artifact.
- Control: Require review for changes to signed-off acceptance criteria.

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

A structured brief is not a complete requirements process; stakeholder approval, change control and traceability remain required.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
