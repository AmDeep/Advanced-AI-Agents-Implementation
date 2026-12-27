# T12. Software factories and dark factories

## Why this pattern exists

Turn an approved specification into a multi-file artifact, compile and test it in an isolated workspace, enforce acceptance gates and publish a checksummed build manifest.

## End-to-end workflow

1. Ingest issue/brief and repository constraints.
2. Create plan and dependency-aware task list.
3. Generate source, tests and documentation as a patch set.
4. Run static checks, formatting, type checks, unit/integration tests and security scans.
5. Run acceptance tests against a clean checkout.
6. Require a release gate and produce artifact provenance.

```mermaid
flowchart TD
  A[Inputs, policy and constraints]
  A --> S1[Ingest issue/brief and repository constraints.]
  S1 --> S2[Create plan and dependency-aware task list.]
  S2 --> S3[Generate source, tests and documentation as a patch set.]
  S3 --> S4[Run static checks, formatting, type checks, unit/integration tes]
  S4 --> S5[Run acceptance tests against a clean checkout.]
  S5 --> S6[Require a release gate and produce artifact provenance.]
  S6 --> Z[Evaluate acceptance and verify outputs]
  Z --> R[Write trace, metrics and artifact manifest]
```

## Code map

- `src/agentlab/factory.py`
- `src/agentlab/pipeline.py`

## Regression tests

- `tests/test_factory_project.py`
- `tests/test_pipeline.py`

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
| `accepted` | `true` | `""` |
| `compile_ok` | `true` | `""` |
| `execution_ok` | `true` | `""` |

## Failure modes

- Agents may alter tests to make a patch pass.
- Generated code may leak secrets or include unsafe dependencies.
- A green local run may not reproduce on clean CI.

## Controls and operating guidance

- Protect test policy and critical files.
- Run in an ephemeral workspace and pin dependencies.
- Require independent review and signed artifacts for production release.

## Primary references

- https://github.com/openhands/software-agent-sdk
- https://github.com/swe-agent/SWE-agent
- https://github.com/OpenHands/benchmarks
- https://openai.com/index/harness-engineering/

## Run

From the repository root:

```bash
python -m agentlab topic-lab software-factories --output-dir reports/topic-labs/software-factories
```

Run every topic:

```bash
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
```

## Evidence boundary

Generated code runs only inside the declared local validation harness; promotion requires review, dependency checks and isolated execution.

The lab runs the registered deterministic demo as one reference workflow. Workflow steps explain the complete process contract; they are not represented as independently scheduled runtime calls. See the topic guide and [`docs/research/source-catalog.md`](../../../docs/research/source-catalog.md) for research context, version notes, adaptation decisions and non-claims.
