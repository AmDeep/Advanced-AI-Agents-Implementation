# ADR 0004: Mock Computer-Use Boundary

- Status: Accepted
- Decision date: 2026-12-27

## Context

Real desktop/browser control can expose accounts, files, payment systems, or destructive actions. A portfolio demo should not silently control the host.

## Decision

Ship only a mock desktop. Require exact action schemas, target allowlists, unique action IDs, bounded text, and step/action budgets. Verify the final observation before declaring completion.

## Consequences

- Offline tests safely exercise the observe-plan-act-verify loop.
- This does not test visual grounding, browser security, or actual computer-use behavior.
- A real adapter needs isolation, least privilege, confirmation for irreversible actions, audit trails, and emergency stop.
