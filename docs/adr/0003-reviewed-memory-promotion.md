# ADR 0003: Human Review Before Semantic Memory Promotion

- Status: Accepted
- Decision date: 2026-12-27

## Context

A self-improving agent can learn from successful, repeated behavior, but memory can also be poisoned by prompt injection, mistaken inferences, private data, or one-off events.

## Decision

Store task episodes with explicit session scope. Repeated patterns may become semantic-memory candidates, but candidates are not automatically trusted global facts. Human review and provenance are required before promotion.

## Consequences

- Fewer automatic learning effects, but safer control of scope and truth.
- Production deployment still needs tenant identity, retention, deletion, encryption, and access controls.
