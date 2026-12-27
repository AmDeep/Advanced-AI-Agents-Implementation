# persistent-agents

Workflow: `persistent-agent-memory` v`1.0.0`.

This reference project runs offline and uses deterministic or synthetic fixtures. It is designed to make the data flow, step graph, state changes, tests and evidence inspectable.

## Steps

1. **write_episodes** — Execute workflow stage.
2. **recover** — Execute workflow stage.
3. **distill** — Execute workflow stage.
4. **verify** — Execute workflow stage.

## Outputs

- `scenario.json`, `inputs.json`, `workflow.json`: project contract.
- `steps/`: durable output from each completed stage.
- `events.jsonl`, `engine.sqlite3`: append-only workflow events and idempotent result ledger.
- `acceptance.json`, `run_summary.json`: outcomes and event-chain verification.
- `artifact_manifest.json`: SHA-256 integrity manifest.
