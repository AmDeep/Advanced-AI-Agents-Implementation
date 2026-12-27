# T05. Computer-use agents (CUA)

## Why this pattern exists

Operate a mock desktop through observe-plan-act-observe, validate every action schema, verify visible postconditions, and stop when a control is absent or the action budget is exhausted.

## End-to-end workflow

1. Observe the current screen and allowed controls.
2. Select an action only from the registered action vocabulary.
3. Validate target and arguments before dispatch.
4. Apply step and action budgets plus idempotency keys.
5. Observe again and verify the requested state transition.
6. Stop on unexpected page state, missing control or failed verification.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Observe the current screen and allowed controls.]
  S1 --> S2[Select an action only from the registered action vocabulary.]
  S2 --> S3[Validate target and arguments before dispatch.]
  S3 --> S4[Apply step and action budgets plus idempotency keys.]
  S4 --> S5[Observe again and verify the requested state transition.]
  S5 --> S6[Stop on unexpected page state, missing control or failed verific]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/cua.py`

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
| `success` | `true` | `""` |
| `steps_in_trace` | `gte` | `4` |
| `final_title` | `eq` | `"Report Preview"` |

## Failure modes

- Screenshots and page text are untrusted content.
- Blind retries can submit duplicate transactions.
- Model-generated coordinates or targets can escape intended scope.

## Controls and operating guidance

- Use isolated browser/VM accounts with least privilege.
- Require human approval for sensitive or irreversible side effects.
- Bind the approval to the exact action, target and arguments.
- Keep screenshot, action, observation and verification evidence.

## Primary references

- https://developers.openai.com/api/docs/guides/tools-computer-use
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool
- https://arxiv.org/abs/2404.07972

## Run

From the repository root:

```bash
python -m agentlab topic-lab computer-use-agents --output-dir reports/topic-labs/computer-use-agents
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The implementation uses a mock desktop. Real CUA requires a dedicated session, bounded permissions, action-bound approvals and cleanup.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
