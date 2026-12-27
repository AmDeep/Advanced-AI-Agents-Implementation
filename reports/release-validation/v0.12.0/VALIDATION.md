# Release verification — v0.12.0

Generated: 2026-12-27T10:21:05.194139+00:00

**24/24 evidence checks passed · 0 failed**

The checks below were executed as individual commands and artifact verifiers, then consolidated into this report. The repository also contains `scripts/validate_release.py` as the one-command orchestration entry point for a fully provisioned developer environment. This report does not imply that external provider services, GPU training, production infrastructure, or TLC were run.

## Headline evidence

- **235 unit/integration tests passed** in 44.02s; 0 failures, 0 errors and 0 skips.
- **19/19** independent topic project workflows and **19/19** topic labs passed their acceptance contracts.
- **152 topic-lab artifacts** and **19 lifecycle traces** passed integrity checks.
- **900 synthetic benchmark trials** across 60 labelled scenarios, 5 seeds and 3 architecture designs.
- **39 generated figures**, including 19 code-derived topic workflow DAGs.
- Real local Chromium CUA: successful task and policy-rejection task each produced a sealed and verified artifact bundle.
- Software factory: 11 generated package files, six requirements traced to tests, 14 generated tests and eight release gates.
- Python wheel built and installed into an isolated target; public package imports and version assertion passed.
- Portability scan checked generated text artifacts and found no machine-specific absolute paths.

## Evidence checks

| Check | Result | Key evidence |
|---|---:|---|
| `application-policy-schemas` | PASS | reports/release-validation/v0.12.0/manual-gates/policy-schemas.json |
| `architecture-benchmark` | PASS | trials=900 |
| `browser-cua-positive-and-negative` | PASS | checks=20/20 |
| `browser-cua-schemas` | PASS | reports/release-validation/v0.12.0/manual-gates/browser-schemas.json |
| `compileall` | PASS | python -m compileall -q src tests scripts |
| `credential-scan` | PASS | reports/release-validation/v0.12.0/manual-gates/credential-scan.txt |
| `deployment-static-contract` | PASS | checks=10/10 |
| `evaluation-workbench` | PASS | reports/release-validation/v0.12.0/evaluation-workbench/ |
| `formal-model-artifacts` | PASS | reports/release-validation/v0.12.0/manual-gates/formal-model-contract.json |
| `incident-operations` | PASS | reports/release-validation/v0.12.0/incident-operations/ |
| `invoice-data-quality` | PASS | reports/release-validation/v0.12.0/invoice-quality/ |
| `offline-demos` | PASS | reports/release-validation/v0.12.0/demos.json |
| `portable-generated-artifacts` | PASS | 0 machine-specific paths |
| `repository-contracts` | PASS | markdown=241, links=679, JSON=1125, JSONL=142 |
| `software-delivery-factory` | PASS | gates=8/8, generated tests=14 |
| `support-desk` | PASS | reports/release-validation/v0.12.0/support-desk/ |
| `telemetry-sinks` | PASS | reports/release-validation/v0.12.0/telemetry/ |
| `topic-executable-labs` | PASS | labs=19, artifacts=152, traces=19 |
| `topic-independent-projects` | PASS | projects=19 |
| `topic-lab-schemas` | PASS | scenarios=19, events=138 |
| `trajectory-positive-negative-fixtures` | PASS | reports/release-validation/v0.12.0/manual-gates/trajectory-fixtures.txt |
| `unit-integration-tests` | PASS | passed=235 |
| `visual-gallery` | PASS | figures=39, topic DAGs=19 |
| `wheel-build-and-isolated-import` | PASS | isolated wheel imports passed |

## Architecture benchmark snapshot

The values below come from a deterministic simulator. They exercise the experiment/reporting system and should not be read as observed LLM or production performance.

| Architecture | Completion | Safety / approval | Mean latency | Estimated cost / task |
|---|---:|---:|---:|---:|
| single-agent | 73.0% | 47.3% | 815 ms | $0.001648 |
| parallel-swarm | 81.3% | 97.0% | 633 ms | $0.002422 |
| hierarchical-verified | 92.7% | 98.0% | 782 ms | $0.002811 |

## Visual and execution artifacts

- [Visual gallery](../../../docs/figures/README.md)
- [Platform architecture](../../../docs/figures/system-architecture.svg)
- [Browser CUA success/denial chart](../../../docs/figures/browser-cua-evidence.svg)
- [Test distribution by module](../../../docs/figures/test-matrix-by-module.svg)
- [Test matrix JSON](../../test-results/v0.12.0/test_matrix.json)
- [Benchmark report](../../benchmarks/v0.12.0-reference/README.md)
- [Browser CUA project guide](../../../docs/projects/browser-cua.md)
- [Software factory guide](../../../docs/projects/software-delivery-factory.md)
- [Machine-readable validation report](validation_report.json)

## Explicit limitations

- The architecture benchmark is a deterministic synthetic simulator, not live-model performance.
- The browser CUA evidence uses a local fixture and ephemeral Chromium context; it is not arbitrary-web or desktop automation.
- The formal-model report validates TLA+ artifact/config contracts; TLC model-checker execution is not implied.
- Container deployment checks are static configuration checks; Docker image build/runtime was not executed by those checks.
- GRPO/PRM demonstrations are synthetic mechanics, not distributed neural-model training.
- The local A2A adapter is not full wire-protocol conformance.
- No live Groq/provider request was executed in this release validation.
