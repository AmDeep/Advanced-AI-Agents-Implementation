# ADR 0001: Offline-First Reference Runtime

- Status: Accepted
- Decision date: 2026-12-27

## Context

A portfolio must be clonable and runnable without private credentials, paid APIs, or network access. Live-provider tests are fragile and may incur cost.

## Decision

Use the Python standard library for the core runtime and default to a deterministic provider. Keep Groq behind an optional adapter installed with an extra and enabled only by an explicit command and environment variable.

## Consequences

- Local tests are reproducible and suitable for CI.
- A deterministic rule engine is not a language model; live behavior must be separately verified.
- Provider-specific tokenization, error semantics, and costs are approximations until tested against the live provider.
