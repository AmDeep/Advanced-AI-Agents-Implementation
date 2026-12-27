# Software Delivery Factory

A standalone, deterministic spec-to-release application. It treats a project brief as a contract, creates a multi-module Python package, proves requirement-to-test traceability, runs static and runtime gates, tests the generated CLI, and seals a complete release evidence bundle.

![Factory architecture](../figures/software-factory-architecture.svg)

![Factory workflow](../figures/use-case-software-delivery-factory.svg)

![Factory reference gate results](../figures/software-factory-gate-results.svg)

## Goals and non-goals

**Goals:** make every stage visible; reject malformed or unsafe briefs; generate a reusable package with a real API and CLI; prove that requirements map to named tests; detect blocked imports and dangerous calls; bound compile/test subprocesses; preserve failure diagnostics; and verify output integrity independently.

**Non-goals:** unconstrained autonomous code generation, execution of arbitrary user-supplied source, a hardened sandbox, dependency installation from an untrusted index, signing with a production trust root, or an SBOM attestation service.

## Architecture and package boundaries

```text
agentlab.software_factory/
├── models.py       typed brief, policy, build plan and run records
├── brief.py        strict JSON brief loading and validation
├── generator.py    deterministic multi-module package templates
├── analyzer.py     AST import allowlist and dangerous-call policy
├── runner.py       bounded compile/test subprocess execution
├── artifacts.py    SHA-256 manifest and independent verification
└── application.py  orchestration, gates, event records and reports
```

The old `agentlab.use_cases.software_delivery_factory` path remains as a compatibility re-export.

## End-to-end flow

1. **Load and validate brief:** exact field set, safe Python package identifier, bounded strings, unique requirement IDs and unique `test_*` acceptance mapping.
2. **Plan:** write `build_plan.json`, including the expected file tree and quality gates.
3. **Generate:** render 11 files: package metadata, domain models, policy, scorer, service, CLI, module entrypoint, two test modules and README. Generation is fixed-template and deterministic.
4. **Trace:** parse the generated test modules and verify that every requirement's acceptance test exists as a concrete test function.
5. **Static policy:** parse every generated Python file. Production and test code have separate import allowlists. Reject non-allowlisted imports, dynamic execution primitives, process-launch calls and path escapes.
6. **Compile:** run Python compile checks with a timeout, bounded output and best-effort POSIX CPU, address-space, file-size and file-descriptor limits.
7. **Unit tests:** run the generated test suite in a clean subprocess environment with time and output caps.
8. **CLI smoke:** execute the generated package using a representative JSON case and parse the response. Expected score for the fixture is 35.
9. **Seal:** export a README, ordered stage events, gate reports, test/compile output, release report and SHA-256 artifact manifest.
10. **Independent verification:** re-read the manifest, verify every digest and byte count, reject missing/unmanifested files, and reject any manifest path that escapes the bundle.

## Run

```bash
python -m agentlab use-case software-delivery-factory \
  --release-brief examples/projects/software-delivery-factory/specs/brief.json \
  --output-dir reports/use-cases/software-delivery-factory/my-run
```

The output directory must be empty. A successful sample has eight passed gates, six of six requirement mappings, fourteen generated unit tests passing, an observed CLI score of 35, and a complete manifest. The checked-in reference output is `reports/use-cases/software-delivery-factory/v0.12.0-reference/`.

## Extending the factory

- Replace `RiskServiceTemplate` with a template registry keyed by brief `template_id`.
- Add explicit architecture/ADR requirements, dependency policy, test coverage threshold, mutation testing and package build verification.
- Add lockfile generation and offline dependency wheelhouse support.
- Add container/VM runners behind a `Runner` protocol. Do not mistake AST checks or `subprocess` resource limits for a hostile-code sandbox.
- Add provenance signing with a managed trust root and SLSA attestations. A plain SHA-256 manifest detects modification but does not authenticate the producer.
- Add human design review, code review and approval gates before publication.

## Security notes

The brief cannot specify raw code or shell commands. The generator uses a static template, and the test runner clears most inherited environment state. POSIX limits are best-effort and are not uniformly available across platforms. There is no network isolation guarantee. Treat generated output as untrusted until moved to a proper OS-enforced isolation boundary.

## Research basis

See the [source catalogue](../research/source-catalog.md) and [reference implementation map](../research/reference-implementation-map.md). Design influences include OpenAI's harness engineering and Codex architecture, SWE-agent's tool/interface constraints, Dagger's typed build graph, OpenHands' runtime separation, and NIST SSDF. The design borrows principles; it does not claim protocol, tool or security certification equivalence.
