# T14. Spec-driven and brief engineering

## Why this pattern exists

Validate a brief before implementation, convert it into acceptance criteria and ensure vague or incomplete inputs are rejected before work begins.

## End-to-end workflow

1. Capture outcome, stakeholders, constraints, non-goals, risks and dependencies.
2. Make acceptance criteria measurable and uniquely identified.
3. Validate completeness and reject ambiguity.
4. Derive implementation plan and task breakdown.
5. Tie tests and deliverables back to each acceptance criterion.
6. Record changes to the brief and re-run affected checks.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Capture outcome, stakeholders, constraints, non-goals, risks and]
  S1 --> S2[Make acceptance criteria measurable and uniquely identified.]
  S2 --> S3[Validate completeness and reject ambiguity.]
  S3 --> S4[Derive implementation plan and task breakdown.]
  S4 --> S5[Tie tests and deliverables back to each acceptance criterion.]
  S5 --> S6[Record changes to the brief and re-run affected checks.]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/specs.py`
- `src/agentlab/factory.py`

## Regression tests

- `tests/test_factory_graph_context.py`
- `tests/test_factory_project.py`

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
| `valid_brief_errors` | `len_eq` | `0` |
| `invalid_brief_errors` | `len_gte` | `1` |

## Failure modes

- Vague acceptance criteria allow untestable completion claims.
- Scope creep enters as unreviewed assumptions.
- A plan is mistaken for implementation evidence.

## Controls and operating guidance

- Keep spec, plan, task list and implementation separate.
- Use traceability from requirement to test and artifact.
- Require review for changes to signed-off acceptance criteria.

## Primary references

- https://github.github.com/spec-kit/
- https://github.com/github/spec-kit
- https://openai.com/index/harness-engineering/

## Run

From the repository root:

```bash
python -m agentlab topic-lab spec-driven-engineering --output-dir reports/topic-labs/spec-driven-engineering
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

A structured brief is not a complete requirements process; stakeholder approval, change control and traceability remain required.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
