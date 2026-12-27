# Quality assurance and evidence policy

## Quality gates

The repository uses multiple independent checks because syntax validity, unit tests, scenario completion, security policy, and artifact integrity are different properties.

| Gate | Command / tool | What it proves | What it does not prove |
|---|---|---|---|
| Syntax | `python -m compileall -q src tests examples scripts` | Python files parse and byte-compile | Runtime correctness |
| Unit/integration | `python -W error::ResourceWarning -m unittest discover -s tests -v` | Checked-in behavioral contracts pass in this interpreter | Correctness outside covered inputs/environments |
| Demo smoke matrix | `python -m agentlab demo all` | Every registered deterministic demo completes | Real LLM quality or live provider performance |
| Invoice E2E | `python -m agentlab workflow invoice-quality ...` | Declared brief, pipeline and artifact gates work on the sample | Accounting correctness for real source data |
| Software factory | `python examples/run_factory_project.py` | Brief, path, AST, compile and trusted sample unit-test gates work | Safe execution of hostile generated code |
| Trajectory fixtures | `python scripts/verify_trajectory_fixtures.py` | Positive trace is accepted and negative trace is rejected | Truthfulness of natural-language observations |
| Environment evaluations | `python scripts/run_environment_evaluation.py` | Exact terminal-state paths and side-effect counts match the case contract | Correctness of an external system not represented by the fixture |
| Topic-lab evidence | `python -m agentlab topic-lab all ...` then `python scripts/verify_topic_lab_artifacts.py ...` | All 19 contracts pass; ordered lifecycle traces and SHA-256 manifests are valid | The prose workflow steps are separate runtime nodes; each lab executes its documented mapped reference demo |
| Grader calibration | `python scripts/run_grader_calibration.py` | Confusion matrix and deployment decision are calculated on labelled examples | Generalization to unseen tasks or semantic grading quality |
| Documentation/contracts | `python scripts/check_repository_contracts.py` | Local Markdown links resolve; JSON and JSONL fixtures parse; all 19 topic pages exist | Semantic accuracy of research references |
| JSON Schema execution | `python scripts/validate_topic_lab_schemas.py` | Topic scenarios, output events and artifact manifests validate against draft 2020-12 schemas | All application data models validate against these schemas; the check is scoped to topic-lab artifacts |
| Secret scan | `python scripts/check_secrets.py` | Known credential-like patterns are absent from scanned repository files | Absence of every secret format or a clean Git history |
| Artifact integrity | `python scripts/verify_artifacts.py <run-directory>` | Each manifest entry's path, size and SHA-256 match | Business correctness of the artifact content |

## Dataset discipline

1. Keep fixture IDs stable and inputs synthetic or explicitly licensed.
2. Separate training, calibration, validation, and final test examples. Do not tune a prompt against the final holdout and then report it as untouched.
3. Version the dataset, task instructions, verifier, model/provider, decoding parameters, and runtime environment.
4. Include positive, negative, boundary, adversarial, timeout, malformed-output, and recovery cases.
5. Report category-level and severity-level metrics. A high average must not conceal a critical failure.
6. Report sample size and uncertainty. Wilson intervals in this project quantify binomial uncertainty for the supplied finite trials only.
7. Keep human-labelled calibration data independent from the grader implementation and record disagreement.

## Release evidence

The current checked-in evidence is under `reports/release-validation/v0.12.0/`, with the test matrix under `reports/test-results/v0.12.0/`, benchmark artifacts under `reports/benchmarks/v0.12.0-reference/`, and browser/factory artifacts under `reports/use-cases/`. `reports/REFERENCE_RESULTS.md` summarizes the headline counts and evidence boundaries.

The CI matrix declares Python 3.10–3.13. The local validation report only reflects the interpreter named in `validation_report.json`; the CI workflow is required to establish the cross-version matrix on the hosting service.

## Live-provider evidence

Groq is optional. A live test is valid only when a real API request returned a response, and should record model name, request timestamp, usage, status, sanitized error details, and the fact that the test may incur provider charges. This offline reference build does not claim that a live Groq response was observed.


## Research-led portfolio evidence gates

The release matrix runs all 19 topic labs and verifies each run's acceptance checks, recorded workflow contract, ordered lifecycle trace and SHA-256 artifact manifest. Run records include the Python interpreter and platform metadata for reproducibility. A deterministic adversarial grader-calibration fixture is expected to report false positives and a rejected deployment decision; a rejected candidate grader is not counted as a test failure. The checked-in TLA+ queue specification receives static artifact-contract checks in normal CI. TLC execution is optional and must be reported separately when the external TLA+ tools distribution is installed and run.


## Release validation command

Run `python scripts/validate_release.py` to execute the offline release matrix, regenerate isolated evidence bundles, build and install the wheel in a temporary target, and run an installed-package CLI smoke test. The current report is checked in at `reports/release-validation/v0.12.0/`. Docker build/runtime and live provider checks are intentionally excluded unless run separately in a suitably provisioned environment.
