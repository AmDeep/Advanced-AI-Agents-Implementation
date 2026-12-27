# agent-swarms

Workflow: `agent-swarm-incident-triage` v`1.0.0`.

This reference project runs offline and uses deterministic or synthetic fixtures. It is designed to make the data flow, step graph, state changes, tests and evidence inspectable.

## Steps

1. **plan** — decompose objective and assign specialists
2. **impact** — parallel impact analysis
3. **technical** — parallel technical hypothesis analysis
4. **communications** — parallel customer communication analysis
5. **synthesize** — reconcile specialist outputs
6. **verify** — verify synthesis guardrails

## Outputs

- `scenario.json`, `inputs.json`, `workflow.json`: project contract.
- `steps/`: durable output from each completed stage.
- `events.jsonl`, `engine.sqlite3`: append-only workflow events and idempotent result ledger.
- `acceptance.json`, `run_summary.json`: outcomes and event-chain verification.
- `artifact_manifest.json`: SHA-256 integrity manifest.
