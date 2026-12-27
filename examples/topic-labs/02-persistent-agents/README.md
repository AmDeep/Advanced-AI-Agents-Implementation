# T02. Persistent agents and cross-session memory

## Why this pattern exists

Persist episodic run information, reopen the store in a later process, retrieve only the correct thread/session scope, and treat recalled content as untrusted context.

## End-to-end workflow

1. Capture an episode with session and agent provenance.
2. Commit it to durable storage.
3. Close and reopen the storage layer to simulate process restart.
4. Retrieve only memory in the requested session scope.
5. Inject retrieved facts as untrusted context and keep policy in the system layer.
6. Record what was recalled so it can be audited.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Capture an episode with session and agent provenance.]
  S1 --> S2[Commit it to durable storage.]
  S2 --> S3[Close and reopen the storage layer to simulate process restart.]
  S3 --> S4[Retrieve only memory in the requested session scope.]
  S4 --> S5[Inject retrieved facts as untrusted context and keep policy in t]
  S5 --> S6[Record what was recalled so it can be audited.]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/memory.py`

## Regression tests

- `tests/test_memory_orchestration.py`
- `tests/test_memory_reliability.py`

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
| `reopened_store` | `true` | `""` |
| `records_recovered` | `gte` | `1` |
| `remembered_rule_in_prompt` | `true` | `""` |

## Failure modes

- Cross-tenant retrieval leaks private information.
- Stale or malicious memory is treated as policy.
- A store is mistaken for a workflow checkpoint or event log.

## Controls and operating guidance

- Separate thread checkpoint state from cross-session semantic memory.
- Scope every record by tenant, agent and session in production.
- Use provenance, expiry, deletion and review controls for durable memory.

## Primary references

- https://docs.langchain.com/oss/python/langgraph/persistence
- https://docs.letta.com/configuration/memory
- https://arxiv.org/abs/2310.08560

## Run

From the repository root:

```bash
python -m agentlab topic-lab persistent-agents --output-dir reports/topic-labs/persistent-agents
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Thread checkpoints and cross-session semantic memory are distinct concerns; historical memory is treated as untrusted context.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
