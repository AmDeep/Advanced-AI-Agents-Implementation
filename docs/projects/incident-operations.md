# Use case: incident operations and remediation planning

## Objective

Convert incident observations into bounded diagnosis and remediation proposals. The reference application has read-only health tools and one destructive simulated scaling tool. No infrastructure provider, cluster, cloud account or production service is contacted.

## End-to-end flow

```mermaid
flowchart TD
  A[Incident JSONL] --> B[Schema and service allowlist]
  B --> C[Read-only health diagnostic]
  C --> D[Severity classification]
  D --> E{High / critical?}
  E -->|no| F[Monitor only]
  E -->|yes| G[Create bounded remediation proposal]
  G --> H{Separate signed grant?}
  H -->|no| I[Dry-run / approval required]
  H -->|yes| J[Verify tool + exact args + expiry + signature]
  J --> K[Consume approval once]
  K --> L[Simulated state change]
  F --> M[Audit artifacts]
  I --> M
  L --> M
```

## Key classes

- `IncidentOperationsApplication`: input validation, health diagnostics, severity, proposal and evidence bundle.
- `ActionApprovalAuthority`: HMAC-signed grants bound to exact canonical arguments and expiry.
- `ToolBroker`: allowlist, role, schema, risk and one-time approval checks before handler invocation.
- `ToolDefinition`, `ActionPolicy`, `ActionRisk`, `ActionApproval`: typed policy and tool contracts.

## Run in dry-run mode

```bash
python -m agentlab use-case incident-operations \
  --incidents examples/projects/incident-operations/input/incidents.jsonl \
  --output-dir reports/use-cases/incident-operations
```

The default run executes no remediation. A separately trusted operator integration can issue an in-memory test grant using `issue_operator_approval`, then pass the returned `ActionApproval` object to the application. A field such as `approved_by` in an input file is never accepted as authorization.

## Input and outputs

Input contract: [`incident.schema.json`](../../schemas/incident.schema.json). Policy fixture: [remediation-policy.json](../../examples/projects/incident-operations/specs/remediation-policy.json).

Outputs: `incident_results.json`, `service_state.json`, `run_summary.json` and `artifact_manifest.json`.

## Important boundaries

- Approval grants are one-time only within a `ToolBroker` process. They are not durably consumed across process restarts or multiple replicas.
- The demo HMAC secret is a local fixture only; it is not suitable for production. Use an authenticated approval service and KMS/HSM-backed signing keys.
- The app simulates scaling changes against an in-memory state object.
- `error_rate` thresholds are sample policy values, not operational SLO recommendations.
- An actual change requires a separate adapter, change window / incident policy, RBAC, network egress policy, explicit human confirmation, idempotency at the infrastructure API, post-change health verification and rollback procedure.

## Tests

`tests/test_use_case_applications.py` verifies dry-run default, no hidden mutation, exact-argument grant enforcement, one-time approval and service allowlist validation.

## Versioned remediation policy

Pass `--approval-policy examples/projects/incident-operations/specs/approval-policy.json` to select a policy file. The app validates allowed services, the exact read/write tool set, finite ordered severity thresholds, required approval for critical incidents, maximum replica count, dry-run default and simulation-only execution. The matching JSON Schema is [`incident-approval-policy.schema.json`](../../schemas/incident-approval-policy.schema.json). Policy changes are captured as a version in the output summary. The code rejects policies that disable simulation-only execution or allow input files to mint approvals.
