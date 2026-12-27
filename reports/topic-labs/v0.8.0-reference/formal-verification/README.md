# Formal verification of agent workflows — execution evidence

- **Status:** passed
- **Run ID:** `78fc8557-2570-42bb-8acd-42c3bc5cf70b`
- **Topic:** `T03`
- **Reference demo:** `formal-verification`
- **Runtime:** 0.126 ms
- **Acceptance:** 3/3

## Objective

Represent the workflow as a finite transition system and exhaustively check safety invariants, including a deliberately unsafe variant that must produce a counterexample.

## End-to-end flow

1. State the system state, initial state and transition relation.
2. Write safety invariants as executable predicates.
3. Explore all reachable states within the finite model.
4. Fail on the first invariant violation and preserve a counterexample trace.
5. Review model assumptions and state-space bounds before interpreting the result.

## Acceptance checks

| Path | Operator | Expected | Actual | Result |
|---|---|---:|---:|---|
| `passed` | `true` | `true` | `true` | PASS |
| `visited_states` | `gte` | `2` | `3` | PASS |
| `counterexample` | `null` | `null` | `null` | PASS |

## Implementation map

- `src/agentlab/verification.py`
- `formal/AgentQueue.tla`

## Regression tests

- `tests/test_verification_edges.py`
- `tests/test_verification_grading.py`

## Failure modes and controls

- Failure: An incomplete model omits real transitions.
- Failure: A finite check does not prove unbounded or arbitrary program correctness.
- Failure: Safety properties are confused with liveness properties.
- Control: Keep the model small and explicit.
- Control: Document assumptions and bounds.
- Control: Use TLC/Apalache/TLAPS or an appropriate verifier for production specifications; do not present Python predicates as TLA+ proof.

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

The Python checker explores a finite transition system. TLC is an optional external tool and is not claimed to have run in bundled validation.

The registered deterministic demo executes as one reference workflow. The workflow_steps array is the documented process contract; it is not a claim that each prose step was independently scheduled as a separate runtime operation.
