# T03. Formal verification of agent workflows

## Why this pattern exists

Represent the workflow as a finite transition system and exhaustively check safety invariants, including a deliberately unsafe variant that must produce a counterexample.

## End-to-end workflow

1. State the system state, initial state and transition relation.
2. Write safety invariants as executable predicates.
3. Explore all reachable states within the finite model.
4. Fail on the first invariant violation and preserve a counterexample trace.
5. Review model assumptions and state-space bounds before interpreting the result.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[State the system state, initial state and transition relation.]
  S1 --> S2[Write safety invariants as executable predicates.]
  S2 --> S3[Explore all reachable states within the finite model.]
  S3 --> S4[Fail on the first invariant violation and preserve a counterexam]
  S4 --> S5[Review model assumptions and state-space bounds before interpret]
  S5 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/verification.py`
- `formal/AgentQueue.tla`

## Regression tests

- `tests/test_verification_edges.py`
- `tests/test_verification_grading.py`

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
| `passed` | `true` | `""` |
| `visited_states` | `gte` | `2` |
| `counterexample` | `null` | `""` |

## Failure modes

- An incomplete model omits real transitions.
- A finite check does not prove unbounded or arbitrary program correctness.
- Safety properties are confused with liveness properties.

## Controls and operating guidance

- Keep the model small and explicit.
- Document assumptions and bounds.
- Use TLC/Apalache/TLAPS or an appropriate verifier for production specifications; do not present Python predicates as TLA+ proof.

## Primary references

- https://lamport.azurewebsites.net/tla/tla.html
- https://apalache-mc.org/docs/apalache/index.html
- https://github.com/tlaplus/Examples
- https://arxiv.org/abs/2605.21434

## Run

From the repository root:

```bash
python -m agentlab topic-lab formal-verification --output-dir reports/topic-labs/formal-verification
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The Python checker explores a finite transition system. TLC is an optional external tool and is not claimed to have run in bundled validation.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
