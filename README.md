# Agent Systems Lab

**A reproducible engineering portfolio for advanced agent systems.** This repository is designed to be cloned, installed, tested, executed, inspected, and extended by another engineer. It covers agent orchestration, persistence, verification, evaluation, tool safety, computer-use patterns, training mechanics, software factories, long-horizon reliability, memory, context management, and model routing.

The project is **offline-first**. Core tests and demonstrations require only Python's standard library. A Groq adapter is optional and is never invoked unless explicitly requested.

> **Evidence labels matter.** Checked-in numbers come from deterministic local fixtures. They are not claims about frontier-model performance, production security certification, or an external benchmark leaderboard. Where a component is a pedagogical approximation (for example, synthetic GRPO or a mock desktop), the limitation is stated next to the implementation.

---

## Start here

### Requirements

- Python 3.10 or newer.
- Git.
- No third-party runtime packages for the offline examples.
- Optional: a Groq API key if you explicitly want live text inference. Never commit credentials.

### Install and verify

```bash
# Replace <repository-url> with the URL of your GitHub repository.
git clone <repository-url>
cd agent-systems-portfolio
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -e .
python -m unittest discover -s tests -v
python -m agentlab demo all --output reports/latest_demo_results.json

# Run the documented end-to-end scenario for every topic
python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
python scripts/verify_topic_lab_artifacts.py reports/topic-labs/latest
```

Run the entire end-to-end invoice-quality project:

```bash
python -m agentlab workflow invoice-quality \
  --input examples/projects/invoice-quality/input/invoices.csv \
  --brief examples/projects/invoice-quality/specs/brief.json \
  --output-dir reports/end_to_end/latest
```

Windows PowerShell can use the same command on one line. The workflow produces cleaned data, quarantine records, reconciled metrics, acceptance results, agent review outputs, a trace, benchmark data, persistent SQLite state, and a SHA-256 manifest.

### Expected reference outcome

The synthetic invoice fixture has 14 source rows. The reference workflow:

| Measure | Result |
|---|---:|
| Source rows | 14 |
| Unique invoice IDs before validation | 13 |
| Superseded duplicates removed | 1 |
| Clean records retained | 7 |
| Quarantined rows (invalid + superseded) | 7 |
| Required acceptance criteria | 5 / 5 passed |

Currency totals are kept separate; no FX rates are assumed:

| Currency | Total |
|---|---:|
| CAD | 1,220.00 |
| EUR | 300.00 |
| JPY | 15,000.00 |
| USD | 1,450.00 |

These values are independently pinned in `examples/projects/invoice-quality/expected/expected_outcomes.json` and checked by integration tests.

---

## Portfolio coverage

Each topic has an implementation, test coverage, a runnable demo, documentation, and an explicit statement of what the reference implementation does *not* prove.

| # | Topic | Main implementation | Runnable entry |
|---:|---|---|---|
| 1 | Agent swarms | `orchestration.py` | `demo swarm` |
| 2 | Persistent agents | `memory.py` | `demo persistent-agents` |
| 3 | Formal verification | `verification.py` | `demo formal-verification` |
| 4 | Graders and meta-verification | `grading.py` | `demo graders` |
| 5 | Computer-use agents (CUA) | `cua.py` | `demo cua` |
| 6 | Cross-session and A2A coordination | `a2a.py`, `memory.py`, `orchestration.py` | `demo a2a` |
| 7 | Agent sandboxes | `sandbox.py` | `demo sandbox` |
| 8 | Test-time compute scaling | `scaling.py` | `demo test-time-scaling` |
| 9 | Agent evaluations and trajectory grading | `evaluation.py`, `benchmark.py`, `grading.py` | `demo trajectory-grading` |
| 10 | RLVR, GRPO, process reward models | `learning.py` | `demo grpo` |
| 11 | Continual learning | `learning.py` | `demo continual-learning` |
| 12 | Software factories / dark factories | `factory.py`, `pipeline.py` | `demo software-factory`, `workflow invoice-quality` |
| 13 | Harness engineering | `harness.py`, `tools.py`, `observability.py` | `demo harness` |
| 14 | Spec-driven / brief engineering | `specs.py`, `factory.py` | `demo spec-driven` |
| 15 | Graph and loop engineering | `graph.py` | `demo graph-loops` |
| 16 | Self-improving memory and distillation | `distillation.py`, `memory.py` | `demo memory-distillation` |
| 17 | Long-horizon reliability | `reliability.py`, `memory.py` | `demo long-horizon-reliability` |
| 18 | Context engineering and compaction | `context.py` | `demo context-compaction` |
| 19 | Model and token routing | `routing.py`, `runtime.py` | `demo model-routing` |

Detailed topic pages are in [`docs/topics/`](docs/topics/README.md). The [`portfolio traceability matrix`](docs/portfolio-traceability.md) maps all 19 capabilities to code, runnable entry points, tests, documents, and evidence. Also see the [`quality assurance policy`](docs/quality-assurance.md), architecture, evaluation methodology, research matrix, threat model, known limitations, operations runbook, deployment notes, and ADRs.

---

## End-to-end project: Invoice Data Quality Agent Factory

This is the primary portfolio walkthrough. It is intentionally more than a toy function: the run begins with a structured brief and a synthetic but imperfect CSV, profiles the source, delegates a durable A2A handoff, runs role-based specialists, applies a declared remediation policy, writes multiple outputs, grades the execution trajectory, evaluates acceptance criteria, and produces a provenance manifest.

### Project inputs

- `examples/projects/invoice-quality/specs/brief.json` — objective, constraints, acceptance criteria, out-of-scope items, and risk notes.
- `examples/projects/invoice-quality/input/invoices.csv` — synthetic sample data with a duplicate, missing values, invalid dates, a malformed amount, a negative amount, and an unsupported currency.
- `examples/projects/invoice-quality/expected/expected_outcomes.json` — reference reconciliation values.

### Output bundle

- `cleaned_invoices.csv` — valid normalized invoices, with unique IDs.
- `quarantine.csv` — every invalid or superseded record with source row and reason.
- `metrics.csv` — key counts and currency totals.
- `qa_report.json` — machine-readable profile and quality outcomes.
- `summary.md` — human-readable reconciliation and remediation policy.
- `trajectory.jsonl` — ordered run events with run ID and timestamps.
- `benchmark.json` — repeated deterministic fixture evaluation and a Wilson interval.
- `run_summary.json` — top-level status, acceptance evidence, grade and run metrics.
- `agent_state.sqlite3` — durable memory and message queue for the run.
- `artifact_manifest.json` — SHA-256 checksums and sizes of run artifacts.

### Remediation contract

The sample keeps the latest `updated_at` record for a duplicate invoice identifier; ties prefer the later source row. It trims whitespace, normalizes currency and status case, validates required fields, checks decimal amounts and ISO dates, and quarantines invalid rows. Quarantine is deliberate: no row is silently deleted. This duplicate policy is a configurable example, not universal accounting advice; data owners must approve business rules before production use.

---

## Commands

```bash
# List demos
python -m agentlab list-demos

# One topic at a time
python -m agentlab demo swarm
python -m agentlab demo a2a
python -m unittest tests.test_a2a_lifecycle -v
python -m agentlab demo formal-verification
python -m agentlab demo trajectory-grading
python -m agentlab demo grpo
python -m agentlab demo cua
python -m agentlab demo sandbox

# All topics, as machine-readable output
python -m agentlab demo all --output reports/latest_demo_results.json

# End-to-end sample project
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/latest

# Audit safe and unsafe agent trajectories (the bad fixture should exit 1)
python -m agentlab audit-trajectory examples/trajectories/good.jsonl \
  --allowed-tools profile_csv,remediate_csv --output reports/trajectory_audits/good.json
python scripts/verify_trajectory_fixtures.py
python scripts/check_repository_contracts.py

# Adversarial meta-grader calibration (expected deployment decision: reject)
python scripts/run_grader_calibration.py
python scripts/run_environment_evaluation.py
python scripts/validate_topic_lab_schemas.py

# Static TLA+ artifact contract for queue and task lifecycle (not a model-checker execution)
python scripts/check_formal_model_contract.py
# Optional TLC run for both abstract models; requires an external TLA+ tools JAR
# java -cp "$TLA2TOOLS_JAR" tlc2.TLC -config formal/AgentQueue.cfg formal/AgentQueue.tla
# java -cp "$TLA2TOOLS_JAR" tlc2.TLC -config formal/AgentTaskLifecycle.cfg formal/AgentTaskLifecycle.tla

# Optional TLA+ model-checking with an externally installed TLC JAR
# export TLA2TOOLS_JAR=/path/to/tla2tools.jar
# java -cp "$TLA2TOOLS_JAR" tlc2.TLC -config formal/AgentQueue.cfg formal/AgentQueue.tla

# Groq: optional, live, and billed/rate-limited according to your provider account
python -m pip install -e '.[groq]'
# macOS / Linux: export GROQ_API_KEY="your-rotated-key"
# Windows PowerShell: $env:GROQ_API_KEY="your-rotated-key"
python -m agentlab groq-smoke-test
python -m agentlab ask-groq "Explain a safe tool-call lifecycle."
```

A credential pasted into a chat, issue, notebook, terminal transcript, or source file should be rotated. This repository intentionally does not contain an API key. The Groq provider reads `GROQ_API_KEY` from the environment and supports `AGENTLAB_GROQ_MODEL` to choose a model.

---

## Project structure

```text
agent-systems-portfolio/
├── .github/                 CI, issue and pull-request templates
├── configs/                 Safe example configuration
├── deploy/                  Local reference container deployment
├── docs/
│   ├── adr/                 Architecture decision records
│   ├── formal-methods/      TLA+ model explanation and checker instructions
│   ├── portfolio-traceability.md  Capability -> code -> test -> evidence map
│   ├── quality-assurance.md       Test/evaluation/release evidence policy
│   ├── operations/          Runbooks, CUA/sandbox deployment, release checklist
│   ├── research/            Research matrix, source catalogue and implementation playbook
│   └── topics/              Deep dives for all 19 portfolio topics
├── examples/
│   ├── a2a/                 A2A protocol study fixtures (not conformance fixtures)
│   ├── grading/             Human-labelled grader calibration data
│   ├── topic-labs/          19 scenario-driven end-to-end topic workflows
│   ├── projects/            End-to-end projects with input/spec/expected data
│   ├── evaluations/         Evaluation datasets
│   ├── trajectories/        Good and bad trajectory fixtures
│   └── run_*.py             Standalone runnable entry points
├── formal/                  TLA+ specifications for queue and task lifecycle + TLC configs
├── reports/                 Reference outcomes, 19 topic-lab bundles, validation and end-to-end outputs
├── schemas/                 JSON data contracts, including topic-lab scenario/event/manifest schemas
├── scripts/                 Verification, reporting and packaging utilities
├── src/agentlab/             Shared runtime and implementations
└── tests/                    Unit, integration, safety and regression tests
```

---

## Engineering and safety model

- **Provider boundary:** deterministic offline provider is the default; Groq is explicit opt-in.
- **Tool boundary:** tools are registered explicitly, typed, allowlisted, and fail closed. High-risk local tool calls require a signed approval bound to the exact tool name, arguments and expiry; production systems still need trusted human approval and server-side authorization.
- **Memory boundary:** SQLite memory is scoped by session ID. Distilled semantic facts remain candidates until reviewed and approved.
- **A2A boundary:** the included queue is a local, at-least-once SQLite teaching implementation with leases and dead letters. It is **not** a complete implementation of the public A2A protocol.
- **CUA boundary:** the included desktop is a mock. The agent has a strict action schema, allowlist, action IDs, and step/action caps. It does not control a real computer.
- **Sandbox boundary:** the subprocess harness applies best-effort POSIX process limits but does not remove network access or provide a hardened isolation boundary. Use a container/VM with network egress controls for untrusted code.
- **Verification boundary:** finite-state checking proves properties only over the supplied transition system and invariants. It is not a proof of arbitrary Python or model correctness.
- **Learning boundary:** GRPO and PRM experiments are transparent synthetic/heuristic demonstrations. They do not train or validate a neural model.
- **Routing boundary:** token estimates and model prices are illustrative. Use model-specific tokenizers and current account pricing for real spend control.

Read [`docs/security-threat-model.md`](docs/security-threat-model.md), [`docs/known-limitations.md`](docs/known-limitations.md), and [`SECURITY.md`](SECURITY.md) before adapting the project for production.

---

## Validation and quality gates

```bash
python -m unittest discover -s tests -v
python -m compileall -q src tests examples scripts
python -m agentlab demo all --output reports/ci_demo_results.json
python -m agentlab topic-lab all --output-dir reports/topic-labs/ci
python scripts/verify_topic_lab_artifacts.py reports/topic-labs/ci
python -m agentlab workflow invoice-quality --output-dir reports/end_to_end/ci
python scripts/run_grader_calibration.py
python scripts/check_formal_model_contract.py
python scripts/check_secrets.py
python scripts/check_repository_contracts.py
python scripts/check_deployment_contracts.py
python scripts/validate_release.py
```

Optional development tools:

```bash
python -m pip install -e '.[dev]'
ruff check src tests scripts examples
pytest -q
```

CI runs the test suite and offline workflows across supported Python versions. The generated run data is an auditable local fixture; no live API request is required for the green build.

For deployment guidance beyond the local mock/process demos, read [`docs/operations/cua-deployment.md`](docs/operations/cua-deployment.md), [`docs/operations/sandbox-deployment.md`](docs/operations/sandbox-deployment.md), and the [`Docker Compose reference deployment`](docs/operations/container-deployment.md). The container reference uses a non-root user, read-only root filesystem, dropped capabilities, local-only port binding and a persistent volume; it is not a production tenant/worker platform. The research references and implementation limits are catalogued in [`docs/research/source-catalog.md`](docs/research/source-catalog.md).

See [`reports/REFERENCE_RESULTS.md`](reports/REFERENCE_RESULTS.md), [`reports/release-validation/v0.12.0/VALIDATION.md`](reports/release-validation/v0.12.0/VALIDATION.md), [`reports/release-validation/v0.12.0/`](reports/release-validation/v0.12.0/), [`reports/topic-projects/v0.8.0-reference/`](reports/topic-projects/v0.8.0-reference/), [`reports/topic-labs/v0.8.0-reference/`](reports/topic-labs/v0.8.0-reference/), [`reports/end_to_end/v0.8.0-reference/`](reports/end_to_end/v0.8.0-reference/), and [`reports/README.md`](reports/README.md) for current run evidence. Earlier snapshots are retained and identified as historical in the reports index. The [changelog](CHANGELOG.md) records material portfolio changes.

---

## Extending the lab

1. Start with a problem statement, constraints, non-goals, risks, and measurable acceptance criteria.
2. Add a reusable module and define its boundary contracts.
3. Add deterministic sample inputs and expected outputs.
4. Add success, failure, budget, retry, and safety tests.
5. Add a demo and a topic page explaining the implementation and its limits.
6. Generate a machine-readable run report and update the research matrix where relevant.
7. Run all checks and inspect the artifact manifest before raising a pull request.

Contributions should be reproducible and must distinguish measured evidence from simulated examples. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

MIT. See [`LICENSE`](LICENSE).

---

## v0.8.0: project architecture, applications and evaluation

The v0.8 line advances the portfolio from one-off topic demonstrations toward independently runnable project workflows and complete vertical applications. The new reusable runtime under `src/agentlab/engine/` provides:

- Typed workflow and step contracts, DAG dependency validation, bounded parallel stages, cooperative deadlines and retry policies.
- SQLite event journal with per-run hash chain, persisted step outputs and run-scoped idempotency replay.
- Reverse-order saga compensation for steps that define compensators.
- Capability-based agent discovery with concurrency leases.
- Typed tool broker with allowlists, roles, strict argument contracts and exact-argument approval grants.
- Provider wrappers for token/cost usage accounting, circuit breaking and ordered fallback.
- Vendor-neutral event sinks for memory, JSONL and OpenTelemetry Logs API integration; telemetry failures are fail-open and reported separately from the durable journal.
- Secret-aware journal/event serialization and rejection of credential-like step outputs before idempotency persistence.

The modular Evaluation Workbench lives in `src/agentlab/evaluation_workbench/`: strict case contracts, versioned policy, grader adapters and the orchestration/reporting layer have separate package boundaries, while `agentlab.use_cases.evaluation_workbench` remains a compatibility facade. Topic workflows receive a journal-scoped runtime directory; generated artifacts use workspace-relative references to remain portable across machines.

The workflow engine is intentionally a local reference implementation. It is not a replacement for Temporal or another distributed durable orchestrator. A Python thread cannot be forcefully preempted; handlers must cooperatively check deadlines or run in a separately isolated worker process. See [architecture v0.8](docs/architecture-v2.md) and the [production-readiness matrix](docs/operations/production-readiness-matrix.md).

### Run all 19 independent topic projects

```bash
python -m agentlab project-lab all --output-dir reports/topic-projects/reference-run
```

Each project has its own workflow module in `src/agentlab/topic_projects/`. Its run bundle includes the scenario contract, workflow graph, inputs, per-step outputs, SQLite journal, JSONL events, acceptance report, run summary and SHA-256 manifest. Detailed stage-by-stage explanations, metrics and production gaps are in [topic project implementations](docs/topic-project-implementations.md).

### Run the vertical applications

The Evaluation Workbench is packaged as four focused modules (`models`, `policy`, `graders`, `application`) with a backwards-compatible use-case import. See the [modular project guide](docs/projects/evaluation-workbench.md) and its complete [`examples/projects/evaluation-workbench/` fixture package](examples/projects/evaluation-workbench/README.md).

**Grounded support desk** — batch ticket ingestion, intent classification, local BM25-style knowledge retrieval, PII treatment, citation and unsupported-claim gates, customer-response drafts, SQLite state transitions and human review queue. It never sends messages.

```bash
python -m agentlab use-case support-desk \
  --tickets examples/projects/support-desk/input/tickets.jsonl \
  --knowledge-dir examples/projects/support-desk/kb \
  --policy examples/projects/support-desk/specs/policy.json \
  --output-dir reports/use-cases/support-desk
```

**Incident operations** — incident schema validation, read-only service diagnostics, severity classification, bounded remediation proposals, signed action-specific approval checks, dry-run defaults and simulated state mutation.

```bash
python -m agentlab use-case incident-operations \
  --incidents examples/projects/incident-operations/input/incidents.jsonl \
  --approval-policy examples/projects/incident-operations/specs/approval-policy.json \
  --output-dir reports/use-cases/incident-operations
```

The incident sample has no live infrastructure adapters. Approvals are typed, signed objects issued through a separate trusted operator integration; an `approved_by` value in an input file is not authorization. See [support desk architecture](docs/projects/support-desk.md) and [incident operations architecture](docs/projects/incident-operations.md).

**Evaluation and release-gating workbench** — separates calibration from holdout data, compares evidence-only and hardened graders, reports confusion matrices and confidence intervals, grades trajectories, and blocks release on high-risk false positives or trajectory failures.

```bash
python -m agentlab use-case evaluation-workbench \
  --evaluation-cases examples/projects/evaluation-workbench/input/cases.jsonl \
  --evaluation-policy examples/projects/evaluation-workbench/specs/evaluation-policy.json \
  --output-dir reports/use-cases/evaluation-workbench
```

See [evaluation workbench architecture](docs/projects/evaluation-workbench.md).

### Optional local API control plane

For a loopback-only container reference, set `AGENTLAB_CONTROL_TOKEN` and run `docker compose -f deploy/docker-compose.yml up --build -d`. See the [container deployment runbook](docs/operations/container-deployment.md). This Compose target is deliberately a local single-process service, not a production multi-tenant worker cluster.


```bash
python -m pip install -e '.[server]'
export AGENTLAB_CONTROL_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m agentlab serve --host 127.0.0.1 --port 8765
```

The FastAPI control plane authenticates a local bearer token and exposes project discovery, synchronous run creation, pagination, run summaries and run events. It is a single-process development API, not a distributed worker fleet. Do not expose it publicly. Read the [API security and operating guide](docs/control-plane.md).

### Research-to-code traceability

The [research-to-implementation map](docs/research/reference-implementation-map.md) ties all 19 topics to official specifications, papers and open-source architectures, then identifies the modules that apply each design pattern and the known differences. In particular, it distinguishes local A2A-inspired task semantics from protocol conformance, mock CUA from live desktop control, a subprocess harness from a hostile-code sandbox, and synthetic GRPO mechanics from neural-model training.

### Full verification

```bash
python -m unittest discover -s tests -v
python scripts/check_repository_contracts.py
python scripts/check_formal_model_contract.py
python scripts/verify_trajectory_fixtures.py
python scripts/check_secrets.py
```

The test suite includes workflow concurrency, retries, resume/idempotency, compensation, approval replay prevention, provider fallback, usage limits, control-plane auth and both vertical applications. Optional server tests are skipped if the server extra is not installed.

### Event telemetry and operator diagnostics

The shared engine supports multiple secondary event sinks. Try the self-contained example with a deliberately unavailable collector:

```bash
python examples/telemetry/telemetry_sink_demo.py --output-dir reports/telemetry-demo
```

The workflow still completes and the SQLite hash chain remains valid; telemetry sink errors are reported separately. For an application-configured OpenTelemetry Logs API bridge, install `pip install -e '.[observability]'`. See [observability operations](docs/operations/observability.md), [support policy](schemas/support-policy.schema.json) and [incident policy](schemas/incident-approval-policy.schema.json).

---

## v0.9.0: architecture benchmarks, visual evidence and workflow diagrams

This release adds a reproducible architecture benchmark and a visual system tied directly to the executable project definitions.

### Architecture benchmark

The seeded benchmark compares three coordination architectures across 60 labelled synthetic scenarios and five seeds (900 trial records). It reports completion, safety/approval compliance, latency, p95 latency, token/cost estimates, task-family/risk/difficulty slices, case-cluster bootstrap confidence intervals and paired case-cluster comparisons.

```bash
python -m agentlab benchmark-architectures \
  --dataset examples/benchmarks/architecture-scenarios.jsonl \
  --output-dir reports/benchmarks/my-run \
  --seeds 11,29,47,71,101

python scripts/validate_benchmark_dataset.py
```

**Evidence boundary:** this benchmark is a seeded synthetic simulator, not a measurement of real LLM or production-agent performance. Exact probabilities, resource multipliers and the illustrative synthetic token price are recorded in `benchmark_summary.json`. Repeated seeds are averaged within each case before the main case-cluster bootstrap; they are not treated as independent scenario observations. See [`docs/benchmarking-architecture.md`](docs/benchmarking-architecture.md).

### Visual portfolio

The generated visual gallery is at [`docs/figures/README.md`](docs/figures/README.md). It contains the platform architecture, three vertical-app flows, 19 topic-specific workflow DAGs, benchmark charts and module-level test results. Every topic graph is generated from the corresponding Python `WorkflowDefinition`, with SVG, PNG and editable DOT output.

Regenerate:

```bash
python scripts/run_test_matrix.py
python -m agentlab benchmark-architectures --output-dir reports/benchmarks/v0.9.0-reference
python -m pip install -e '.[viz]'
python scripts/generate_portfolio_figures.py
```

The test evidence is recorded in [`reports/test-results/v0.9.0/README.md`](reports/test-results/v0.9.0/README.md), with structured detail in `test_matrix.json`. The benchmark output is in [`reports/benchmarks/v0.9.0-reference/README.md`](reports/benchmarks/v0.9.0-reference/README.md).

### New modules

- `agentlab.benchmarking`: typed benchmark cases, deterministic architecture simulator, repeated-run experiment manager, confidence intervals, paired comparisons and multi-format exports.
- `agentlab.visualization`: source-derived workflow DAGs, platform/application diagrams and benchmark/test charts.

New commands:

- `agentlab benchmark-architectures`
- `python scripts/validate_benchmark_dataset.py`
- `python scripts/run_test_matrix.py`
- `python scripts/generate_portfolio_figures.py`

Install the optional figure generator with `pip install -e '.[viz]'`. The checked-in SVG/PNG figures can be viewed without installing that extra.


---

## v0.12.0: real-browser CUA, negative-path evidence and richer visual diagnostics

This release adds a Playwright-backed browser computer-use project beside the original deterministic mock desktop lab. It runs against a checked-in local HTML dashboard using a fresh Chromium context, denied network requests, disabled downloads, bounded semantic observations, unique accessible locators, explicit action budgets, privacy-redacted trajectories and postcondition checks.

### Browser CUA: two-step success path

```bash
python -m pip install -e '.[cua]'
python -m playwright install chromium
python -m agentlab use-case browser-cua \
  --task examples/projects/browser-cua/specs/task.json \
  --fixture-root examples/projects/browser-cua/input \
  --browser-policy examples/projects/browser-cua/specs/policy.json \
  --output-dir reports/use-cases/browser-cua/my-run
```

The checked-in Chromium reference run performs two actions (fill report name, click `Open report`), records three semantic observations, verifies the explicit completion postcondition, and seals nine evidence artifacts. Three screenshots show the initial, intermediate and final page states.

### Negative-path safety evidence

A second local fixture attempts to click a non-allowlisted destructive button. The expected result is `BrowserPolicyError`, zero executed actions, a terminal failed-run event, and a valid eight-artifact manifest. Run both bundle checks with:

```bash
python scripts/verify_browser_cua_artifacts.py
```

This demonstrates both a complete success workflow and a deliberately rejected side-effect attempt. It remains a local browser reference, not arbitrary-web CUA or a hardened OS sandbox.

### Modular software delivery factory

The spec-to-release factory now generates an 11-file Python package, maps six brief requirements to named tests, runs AST security checks, compile checks, 14 generated unit tests, CLI smoke validation, eight release gates and SHA-256 integrity verification. See [factory architecture](docs/projects/software-delivery-factory.md).

### Architecture, tests and figures

The [v3 platform architecture](docs/architecture-v3.md) documents logical planes, authorization and recovery sequences, evidence contracts and extension seams. The [visual gallery](docs/figures/README.md) now includes:

- 19 topic-specific workflow DAGs rendered from executable `WorkflowDefinition` objects (SVG, PNG and DOT);
- five end-to-end application flowcharts and the platform architecture;
- benchmark completion, safety, cost/latency, difficulty, risk-slice and task-family charts;
- module test matrix, test-duration histogram and slowest-test chart;
- workflow complexity comparison;
- factory release gates and browser CUA success-versus-policy-denial evidence;
- actual Chromium screenshots from the checked-in synthetic dashboard.

Regenerate the test results, benchmark and visuals using `scripts/run_test_matrix.py`, `python -m agentlab benchmark-architectures`, and `scripts/generate_portfolio_figures.py`. The benchmark is a seeded synthetic simulator, not a live model benchmark. Test counts and timing are regenerated from the actual test execution.

### Release verification

The one-command release validator is `scripts/validate_release.py`. It runs the regression suite, all topic projects and labs, vertical applications, software factory, real-browser success and rejection checks, integrity/schema/trajectory/security checks, package build/install and visual generation. It records a machine-readable gate report under `reports/release-validation/`. External provider calls, GPU training, hardened VM isolation, full A2A interoperability and TLC model checking remain explicitly outside the offline evidence boundary.

---

## Latest verified evidence — v0.12.0

The current reference release has **235 passing unit/integration tests**, 19 independent topic-project workflows, 19 topic labs, 152 hashed topic-lab artifacts, 19 audited lifecycle traces, and 39 generated visual figures. The detailed machine-readable gate evidence is in [`reports/release-validation/v0.12.0/validation_report.json`](reports/release-validation/v0.12.0/validation_report.json), with the operator-facing summary in [`reports/release-validation/v0.12.0/VALIDATION.md`](reports/release-validation/v0.12.0/VALIDATION.md).

### Platform architecture

![Agent Systems Lab platform architecture](docs/figures/system-architecture.svg)

### Evidence from real local browser execution

![Browser CUA success and policy rejection evidence](docs/figures/browser-cua-evidence.svg)

The positive browser task ran in a fresh local Chromium context with network access disabled. A second run attempted a disallowed destructive action and was rejected before any action executed. Screenshots, observations, redacted trajectories, runtime metadata and per-run manifests are checked in under `reports/use-cases/browser-cua/`.

### Test distribution

![Unit and integration tests by module](docs/figures/test-matrix-by-module.svg)

### Reproducible architecture benchmark

![Architecture completion benchmark](docs/figures/benchmark-completion.svg)

The architecture benchmark contains 900 deterministic synthetic trials (60 labelled cases, five seeds and three coordination designs). It reports completion, safety, approval compliance, latency, estimated cost and risk/difficulty slices. These are simulator results—not live-provider or production measurements. The raw trial records, bootstrap intervals, assumptions and aggregate results are in [`reports/benchmarks/v0.12.0-reference/`](reports/benchmarks/v0.12.0-reference/).

### Rebuild the visual gallery and verification evidence

```bash
python scripts/run_test_matrix.py
python -m agentlab benchmark-architectures \
  --dataset examples/benchmarks/architecture-scenarios.jsonl \
  --output-dir reports/benchmarks/v0.12.0-reference \
  --seeds 11,29,47,71,101
python scripts/generate_portfolio_figures.py
python scripts/check_repository_contracts.py
python scripts/check_secrets.py
```

The gallery includes SVG and PNG figures plus DOT sources for each topic workflow; its manifest uses relative paths so it remains valid after the repository is moved or extracted elsewhere. See [`docs/figures/README.md`](docs/figures/README.md) for all figures and [`reports/test-results/v0.12.0/README.md`](reports/test-results/v0.12.0/README.md) for the full test breakdown.
