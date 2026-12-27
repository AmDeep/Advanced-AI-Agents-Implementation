# Grounded support desk

A reproducible batch support workflow with a local Markdown knowledge base, PII redaction, intent/severity rules, citations, a claim guard, SQLite state transitions and an explicit human-review queue. It only creates drafts and never sends messages.

```bash
python -m agentlab use-case support-desk --output-dir reports/use-cases/support-desk
```

Inputs: `input/tickets.jsonl`, `kb/*.md`, `specs/policy.json`, and `schemas/support-ticket.schema.json`.

Outputs include one draft per ticket, machine-readable QA, a review queue, transition log, SQLite state and a SHA-256 artifact manifest. See [`docs/projects/support-desk.md`](../../../docs/projects/support-desk.md).
