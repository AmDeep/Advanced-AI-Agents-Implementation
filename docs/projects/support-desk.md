# Use case: grounded support desk

## Objective

Turn an input batch of customer tickets into grounded draft responses and a prioritized human-review queue. It deliberately **does not send messages** or perform account actions. The demo is useful for retrieval-grounded response generation, privacy handling, agent workflow controls and human-in-the-loop design.

## End-to-end flow

```mermaid
flowchart TD
  A[JSONL ticket batch] --> B[Schema and unique-ID validation]
  B --> C[PII redaction for internal context]
  C --> D[Rule-based intent / severity classification]
  D --> E[BM25-style local KB retrieval]
  E --> F[Draft with explicit KB citations]
  F --> G[Unsupported-claim and citation gate]
  G -->|pass and low risk| H[Ready-to-send draft]
  G -->|risk / low evidence / failed gate| I[Human review queue]
  H --> J[Persist ticket state + events]
  I --> J
  J --> K[Drafts, metrics, review queue, manifest]
```

## Components

- `SupportTicket`: validated input value object.
- `SupportKnowledgeBase`: deterministic BM25-style local article index.
- `SupportDeskStore`: SQLite state machine with optimistic version checking and append-only ticket events.
- `SupportDeskApplication`: classifier, redaction, retrieval, draft builder, quality gate and artifact writer.

## Run

```bash
python -m agentlab use-case support-desk \
  --tickets examples/projects/support-desk/input/tickets.jsonl \
  --knowledge-dir examples/projects/support-desk/kb \
  --output-dir reports/use-cases/support-desk
```

## Inputs and outputs

Input contract: [`support-ticket.schema.json`](../../schemas/support-ticket.schema.json). Fixtures: [tickets](../../examples/projects/support-desk/input/tickets.jsonl), [knowledge base](../../examples/projects/support-desk/kb/).

The output directory contains `ticket_results.json`, one JSON result and Markdown draft per ticket, `review_queue.json`, `ticket_events.jsonl`, `support_state.sqlite3`, `run_summary.json`, and `artifact_manifest.json`.

## Safety and failure policy

- Security, billing and service-outage categories are always routed for human review.
- Responses cite only retrieved local knowledge article IDs.
- Drafts cannot claim a refund, account unlock, password change or successful remediation.
- PII is redacted in the internal sanitized context. Raw ticket payloads remain in the local application database to support the sample audit trail; production storage needs encryption, retention and access policy.
- Missing or weak retrieval evidence escalates rather than fabricating an answer.
- Duplicate ticket IDs with different payloads fail closed.
- No outbound email, CRM, billing or authentication system is connected.

## Operational considerations

A production deployment should add tenant partitioning, PII classification beyond the sample regexes, encrypted storage, per-tenant retrieval indexes, document ACL filtering, reviewed article versioning, calibrated risk classifiers, a real human-review UI, outbound idempotency and delivery reconciliation.

## Tests

`tests/test_use_case_applications.py` checks batch processing, review routing, PII treatment, duplicate IDs, invalid ticket transitions, citation gates and zero outbound sends. The fixture is synthetic and not representative of a real support workload.

## Policy configuration

The command accepts `--policy examples/projects/support-desk/specs/policy.json`. The policy is validated against the structure in [`support-policy.schema.json`](../../schemas/support-policy.schema.json) and by the application at load time. It explicitly controls automatic-draft categories, forced human-review categories, citation requirements, prohibited claims, and PII handling. This demo fails closed if PII redaction is disabled, if raw input retention is broadened, or if outbound messaging/external actions are enabled. The sample regexes are a teaching control, not a comprehensive PII detector.

The application sanitizes ticket subject/body before classification and retrieval. The raw payload remains only in the local demo SQLite store; exported event metadata and draft artifacts do not repeat the raw customer message. Restrict the local database file and use encryption, retention and access controls for any real data.
