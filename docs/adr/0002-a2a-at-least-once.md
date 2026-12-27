# ADR 0002: At-Least-Once Local Agent Message Delivery

- Status: Accepted
- Decision date: 2026-12-27

## Context

Agent handoffs need persistence and recovery across process restarts. A simple in-memory queue loses pending messages and cannot demonstrate leasing or dead-letter handling.

## Decision

Use a SQLite message table with stable IDs, atomic claims, lease owner/expiry, attempt counts, explicit acknowledgement, retry, and dead-letter state. State delivery semantics as at-least-once.

## Consequences

- Consumers must be idempotent.
- This is single-host reference infrastructure, not a distributed queue.
- Exactly-once external effects require destination-side idempotency or a transactional outbox/inbox.
- This envelope is not a full implementation of the A2A protocol.
