# Changelog

## 0.12.0 - 2026-12-27

### Added
- Added a Playwright-backed Chromium browser CUA package with strict JSON task and policy contracts, fresh browser contexts, network-deny routing, disabled downloads/service workers, bounded DOM observations, semantic action allowlists, action budgets, redacted action values, explicit postcondition checks and SHA-256 evidence bundles.
- Added two-step local browser workflow (fill report name, open report), three actual screenshots, intermediate/final observations, action/trajectory exports and a runtime privacy summary.
- Added a negative policy fixture that attempts a destructive non-allowlisted action and must be rejected before execution; failure runs now seal their own event, result and artifact bundle.
- Added independent success/negative-output verification in `scripts/verify_browser_cua_artifacts.py` and additional adversarial browser-task/policy validation tests.
- Added a modular software delivery factory release evidence bundle with 11 generated package files, six requirement-to-test links, 14 generated tests and eight release gates.
- Added platform architecture v3, logical-plane and trust-boundary documentation, authorization and recovery sequence diagrams, and new figure generation for browser success/denial, test-duration distribution, slow tests and topic workflow complexity.
- Added a generated v0.12.0 benchmark, test matrix and per-project evidence bundle paths.
- Added a machine-readable release verification report, 39-figure gallery, code-derived workflow diagrams, module/test-timing figures and portable relative-path figure manifests.
- Added a repository-wide portability scanner and regression tests; release evidence rejects machine-specific absolute paths in checked-in text artifacts.
- Refreshed the reproducible test evidence to 235 passing tests and consolidated 24 release evidence checks.

### Hardened
- Browser task action fields are type-checked without coercion; malformed non-string values no longer become valid identifiers by string conversion.
- Browser policy JSON checks value types before uniqueness operations, returning controlled validation errors for malformed allowlists.
- Browser CUA now captures sanitized failure events and still seals a manifest after a policy-rejected action.
- Tests assert both positive execution and fail-closed security behaviour. The repository remains explicit that Playwright browser contexts are not OS-level isolation.

### Evidence
- The positive browser run uses Chromium locally: two actions, three observations, nine artifacts and a verified explicit postcondition.
- The negative browser run records a `BrowserPolicyError`, zero executed actions and a valid failure manifest.
- The 235-test matrix passed on the build environment; all 14 browser CUA tests, including Chromium integration, passed.
- The architecture benchmark remains synthetic and must not be interpreted as a real-model or production performance claim.


## 0.6.0 - 2026-12-27

### Added
- Added a persistent local agent directory and task/context/artifact store to complement the existing delivery queue.
- Added capability-based discovery, guarded task-state transitions, optimistic revision checks, restart recovery, append-only status history, typed artifact records and conflict-safe artifact IDs.
- Expanded the A2A topic lab to 10 acceptance checks, including discovery, task completion, context correlation, artifact persistence and queue deduplication.
- Added local descriptor/task JSON Schemas, sample fixtures, 13 focused lifecycle regression tests and a TLA+ task lifecycle abstraction/configuration.
- Expanded the formal-model contract gate to inspect both the lease queue and the task lifecycle model.

### Clarifications
- Task lifecycle and delivery queue are separate state machines; acknowledgement of a delivery envelope is not task completion.
- The new local A2A study adapter is still not wire-protocol conformance. It does not implement official A2A bindings, peer authentication, streaming, push notifications or an interoperability suite.
- Completion freezes the task's artifact set; artifacts are attached only while the task is working.

### Evidence
- The A2A reference demo now checks capability discovery, task/context IDs, `submitted -> working -> completed`, artifact persistence after database reopen, duplicate message rejection and successful delivery.

## 0.5.0 - 2026-12-27

### Added
- Added dedicated operational deployment playbooks for real CUA sessions and isolated execution of untrusted code, including risk gates, egress policy, teardown, artifact quarantine and failure recovery.
- Added JSON Schema contracts for topic-lab scenarios, lifecycle events and artifact manifests.
- Added workflow-contract events and Python/platform metadata to each topic-lab run for better auditability and reproducibility.
- Added terminal-state and side-effect evaluation guidance and expanded the topic-09 reference workflow with environment-based evaluation and pass@k.

### Hardened
- Strengthened topic-lab tests to require a recorded workflow contract, runtime metadata and schema artifacts.
- Expanded release gates and repository-contract checks to cover the new operational and schema references.
- Corrected grader-calibration documentation to report the current nine-case negative calibration result rather than outdated sample counts.

### Evidence
- The topic-lab reference bundles are regenerated from the revised event contract and each manifest is re-verified.
- The local process sandbox and CUA mock remain explicitly non-production boundaries; the operational guides describe separate deployment requirements rather than claiming those controls are implemented here.

## 0.4.0 - 2026-12-27

### Added
- Added 19 scenario-driven topic labs with documented workflows, implementation/test maps, explicit acceptance contracts and per-run evidence bundles.
- Added per-topic generated workflow manifests and source/test traceability in every execution report.
- Added a TLA+ finite lease-queue specification and TLC configuration, with a clear distinction between static artifact checks and an actual TLC run.
- Added an A2A v1.0 study fixture that explicitly distinguishes the local SQLite message bus from protocol interoperability.
- Added an adversarial grader calibration dataset where negation fools a keyword grader; the meta-grader correctly rejects it for failing precision.
- Added a research-to-implementation maturity playbook and expanded source-to-code-to-test evidence gates.
- Expanded CI and release validation to execute and verify all 19 topic labs, inspect the formal model artifact contract and run the grader calibration fixture.

### Evidence
- Reference output bundles are generated for each topic under `reports/topic-labs/reference-run/`.
- All topic-lab manifests and lifecycle traces are verified by `scripts/verify_topic_lab_artifacts.py`.
- The calibration fixture's rejected deployment decision is an expected negative result, not a failing test.
- TLC is optional and external; no TLC model-checking result is claimed unless it is run with a user-provided TLA+ tools JAR.

## 0.3.0 - 2026-12-27

### Added
- Added a policy-aware JSONL trajectory auditor and positive/negative fixtures.
- Added comprehensive topic-to-code/test/demo/output traceability and quality-assurance documentation.
- Added current 2026 research references for A2A v1.0, MCP 2026-07-28, long-horizon CUA, formal verification of agent workflows, long-horizon memory, and GRPO theory.
- Added a documented engineering-fix history and operator recovery guidance.

### Hardened
- Added typed model profile, benchmark case, tool registry, retry and circuit-breaker validation.
- Added thread-safe trace writes, sequence resumption, duplicate artifact rejection, and atomic temporary-file cleanup.
- Added operator-confirmed stale idempotency recovery with side-effect reconciliation warnings.
- Improved queue lease exhaustion, envelope-aware handlers, timestamp ordering, and trajectory integrity checks.

### Evidence
- Offline tests, demos, invoice pipeline, factory example, trajectory audit fixtures, and artifact manifest are checked in under `reports/`.
- Live Groq request validation is not claimed in the offline reference report.

## 0.2.0 - 2026-12-26

- Initial expanded offline-first portfolio with 19 executable topic demos and the invoice-quality/factory sample projects.

## 0.7.0 — modular workflow runtime and vertical applications

- Added reusable DAG workflow engine with typed step contracts, bounded concurrency, retries, idempotency replay, SQLite event journal and saga compensation.
- Added concurrency-aware agent capability registry and context-managed agent leases.
- Added provider circuit breaker, ordered fallback provider and serialized token/cost ledger.
- Strengthened tool contracts and one-time process-local approval consumption; approvals are bound to exact tool arguments and expiry.
- Added separate support desk and incident operations applications, schemas, fixtures, state/event stores, reports and operator documentation.
- Added optional authenticated FastAPI control plane with run index, project discovery, synchronous execution, pagination and event retrieval.
- Added per-topic end-to-end workflow implementation guide and research-to-implementation traceability.
- Added production-readiness matrix, vertical application architecture docs and additional integration tests.
- Reiterated deployment boundaries: local SQLite is not distributed durability, local subprocess limits are not a hostile-code sandbox, mock CUA is not real desktop control, and synthetic GRPO is not neural training.

## 0.8.0 — application gates, telemetry, and policy enforcement

- Added an independent evaluation workbench with calibration/holdout separation, baseline-vs-hardened grader comparison, confusion matrices, Wilson intervals, risk/suite slices, trajectory grading, review queues and release gates.
- Added vendor-neutral workflow telemetry sinks (memory, JSONL, composite and optional OpenTelemetry Logs API) with fail-open exporters and explicit sink-failure reporting.
- Redacted common API-key/bearer patterns from journal event payloads and reject credential-like step outputs before idempotency storage.
- Enforced versioned support and incident policy files at runtime, exposed policy paths through the CLI, and added corresponding JSON Schemas.
- Hardened support ticket IDs against output path traversal; redact PII before classification/retrieval and verify exported artifacts do not re-emit raw customer data.
- Hardened incident input validation and policy-controlled severity thresholds, service allowlists, action approval requirements and replica limits.
- Added regression coverage for policy tampering, telemetry sink failure, high-risk evaluation failures and invalid fixtures.


### Additional v0.8.0 hardening

- Split the evaluation workbench into a dedicated package (`models`, `policy`, `graders`, `application`) while preserving the previous use-case import path.
- Added reusable journal-scoped runtime workspace metadata, traversal-safe workspace path helpers, and portable relative artifact references. Workspace paths no longer pollute workflow input hashes or checked-in event traces.
- Added a loopback-only Docker Compose reference deployment with non-root execution, read-only root filesystem, dropped capabilities, a persistent data volume, required externally supplied token and an explicit static security-contract checker.
- Added a single-command release validator that runs the full offline suite, all 19 independent topic workflows, all 19 topic labs, three vertical applications, telemetry, invoice E2E, schemas, formal artifact checks, trajectory fixtures, secret scan, wheel build/install and isolated installed-wheel smoke tests.
- Added a current v0.8.0 reference-results index and retained earlier reports as clearly marked historical snapshots.

### Verified release evidence

- 168 unit/integration tests passed with `ResourceWarning` promoted to an error.
- 23/23 release-validation gates passed, including wheel build/install and installed CLI/package-data smoke checks.
- All 19 project workflows and 19 topic labs passed with their artifact manifests verified.
- Docker was unavailable in the build environment; container controls were statically checked, not built or run. No TLC, live Groq request, GPU training or real CUA session is claimed.

## 0.9.0 — Architecture benchmarking and visual evidence

- Added a seeded, repeatable benchmark suite comparing single-agent, parallel-swarm,
  and hierarchical-verified architectures over a labelled 60-case synthetic workload.
- Added trial-level JSONL output, stratified slices, Wilson intervals, paired bootstrap
  comparisons, latency/cost/token metrics, and machine-readable CSV/JSON/Markdown reports.
- Added a visual generation pipeline that derives the 19 topic DAG figures directly
  from their executable workflow definitions and generates architecture/use-case diagrams
  plus benchmark and test-result charts.
- Added a structured test-matrix report and visual dashboard index.
- Clarified synthetic evidence boundaries: simulated metrics are not live LLM results.
