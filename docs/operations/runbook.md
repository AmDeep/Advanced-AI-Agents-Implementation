# Operations Runbook

## Daily local verification

From the repository root:

```bash
python -m unittest discover -s tests -v
python -m compileall -q src tests examples scripts
python -m agentlab demo all --output reports/latest_demo_results.json
python -m agentlab workflow invoice-quality \
  --input examples/projects/invoice-quality/input/invoices.csv \
  --brief examples/projects/invoice-quality/specs/brief.json \
  --output-dir reports/end_to_end/latest
python scripts/check_secrets.py
```

Inspect the `status`, `acceptance`, `trajectory_grade`, `meta_grader`, `benchmark`, and `artifact_manifest.json` before treating a run as complete.

## Workflow outputs

A successful invoice workflow writes cleaned rows, quarantine rows with reasons, counts and currency totals, a QA report, human-readable summary, JSONL trajectory, repeated benchmark, top-level run summary, durable SQLite state, and SHA-256 manifest. Do not edit the run outputs manually; rerun into a new directory if you need a new result.

## Triage table

| Symptom | Likely cause | First action |
|---|---|---|
| `brief validation failed` | Missing objective/acceptance item or invalid ID | Inspect `specs/brief.json`; run `ProjectBrief.validate()` |
| Missing CSV columns | Input schema differs from brief | Compare header against `REQUIRED_COLUMNS`; do not silently map columns |
| A row appears in quarantine | Declared validation or duplicate rule | Read `quarantine.csv` reasons and source row |
| A2A message not delivered | Wrong recipient, active lease, duplicate ID, or DLQ | Inspect `message_status()` and `dead_letters()` |
| Worker cannot acknowledge | Lease expired or worker ID mismatch | Reclaim with a new worker; ensure handler is idempotent |
| Grader calibration fails | Rubric false positives/negatives or small sample | Inspect confusion matrix and expand independent calibration set |
| Factory test failure | Syntax error, wrong import path, test assertion | Read `ProjectBuildResult.test_output`; run generated project tests locally |
| Sandbox timeout | Program exceeded wall-time cap or CPU loop | Inspect `timed_out`; use smaller trusted fixture |
| Groq smoke test fails | Missing/rotated key, model access, quota, network, dependency | Inspect sanitized provider error; verify env var and current account access |
| Secret scan fails | Credential-like value in a tracked file | Remove it, rotate it, and re-run scanner; review git history |

## Database care

The reference SQLite files are run evidence. Back up the database before manual inspection. Do not share real user memory data in portfolio examples. For a production service, define retention, deletion, backup, encryption, migration, and multi-writer strategy separately.

## Recovery of stale idempotency records

A `running` idempotency row may indicate a worker crash. Inspect before recovering:

```python
from agentlab.reliability import SQLiteIdempotencyLedger

ledger = SQLiteIdempotencyLedger("reports/end_to_end/reference_run/agent_state.sqlite3")
print(ledger.inspect("external-effect-key"))
# Only after checking the destination system and explicitly accepting the risk:
ledger.recover_stale("external-effect-key", older_than_seconds=1800, operator_confirmed=True)
```

Recovery changes a stale row to `failed`; it does not prove that the external effect did not happen. Reconcile the destination system first. For payments, messages, provisioning, or other non-idempotent effects, use the destination's idempotency facility or an outbox/inbox protocol.

## Recovery after an interrupted long task

1. Identify workflow ID and last checkpoint.
2. Check whether a message is pending, leased, processed, or dead-lettered.
3. Reclaim expired messages only after confirming the prior worker has stopped.
4. Re-run an idempotent step using the original idempotency key.
5. Verify the external destination state before retrying any side effect.
6. Record the recovery action and link it to the original run ID.
