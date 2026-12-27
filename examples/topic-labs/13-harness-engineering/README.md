# T13. Harness engineering

## Why this pattern exists

Run an agent through a controlled harness that owns budgets, context assembly, tool mediation, observability, stop conditions and reproducibility.

## End-to-end workflow

1. Load repository and task context progressively.
2. Validate the request and assign model/tool budgets.
3. Call the model through a provider interface.
4. Validate and authorize every tool action immediately before side effects.
5. Record structured traces, token usage, latency and policy decisions.
6. Stop on budget exhaustion and preserve a reproducible run record.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Load repository and task context progressively.]
  S1 --> S2[Validate the request and assign model/tool budgets.]
  S2 --> S3[Call the model through a provider interface.]
  S3 --> S4[Validate and authorize every tool action immediately before side]
  S4 --> S5[Record structured traces, token usage, latency and policy decisi]
  S5 --> S6[Stop on budget exhaustion and preserve a reproducible run record]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/harness.py`
- `src/agentlab/tools.py`
- `src/agentlab/observability.py`

## Regression tests

- `tests/test_tools_observability.py`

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
| `tokens_spent` | `gte` | `1` |
| `trace` | `len_gte` | `2` |

## Failure modes

- Prompt-only rules are not an enforcement boundary.
- Tool results can include prompt injection.
- Observability can leak secrets or personal data.

## Controls and operating guidance

- Move critical controls into code.
- Redact telemetry and limit retention.
- Give agents repository maps and discoverable docs, not one giant instruction blob.

## Primary references

- https://openai.com/index/harness-engineering/
- https://openai.github.io/openai-agents-python/
- https://www.anthropic.com/research/building-effective-agents

## Run

From the repository root:

```bash
python -m agentlab topic-lab harness-engineering --output-dir reports/topic-labs/harness-engineering
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

The harness is a reference implementation of explicit tool contracts, traces and budget tracking, not an autonomous production coding platform.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
