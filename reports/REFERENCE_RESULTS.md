# Reference results

The current release evidence is v0.12.0. Historical v0.8/v0.9 topic and benchmark snapshots remain available where useful; the superseded v0.8 release-validation directory and earlier v0.7 topic-project bundle have been removed to avoid presenting stale checks as current.

| Evidence | Current result | Report |
|---|---:|---|
| Unit and integration suite | **235 passed; 0 failed** | [`test matrix`](test-results/v0.12.0/test_matrix.json) |
| Release evidence checks | **24 / 24 passed** | [`release validation report`](release-validation/v0.12.0/VALIDATION.md) |
| Independent topic project workflows | **19 / 19 passed** | `release-validation/v0.12.0/topic-projects/` |
| Scenario-driven topic labs | **19 / 19 passed** | `release-validation/v0.12.0/topic-labs/` |
| Topic-lab artifacts and traces | **152 artifacts / 19 traces** | Per-project manifests and trajectory audits |
| Browser CUA | **20 / 20 evidence checks passed** | `release-validation/v0.12.0/manual-gates/browser-cua-verification.json` |
| Software delivery factory | **8 / 8 gates; 14 generated tests** | `reports/use-cases/software-delivery-factory/v0.12.0-reference/` |
| Architecture benchmark | **900 trials / 60 labelled synthetic cases** | [`benchmark report`](benchmarks/v0.12.0-reference/README.md) |
| Visual gallery | **39 figures / 19 topic DAGs** | [`figure gallery`](../docs/figures/README.md) |
| Portability scan | **0 machine-specific paths** | `release-validation/v0.12.0/manual-gates/portable-artifact-scan.txt` |
| Container configuration | **10 / 10 static controls passed** | `release-validation/v0.12.0/manual-gates/deployment-contract.json` |

## Evidence boundaries

The architecture benchmark is a deterministic simulator, not observed provider performance. The browser CUA run is against a checked-in local fixture, not arbitrary websites. Formal checks include TLA+ model/config artifacts but do not claim TLC execution. Deployment checks are static; Docker runtime is not claimed. GRPO/PRM exercises are synthetic rather than distributed neural-model training. No live Groq request is included.
