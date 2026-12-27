# Computer-use agent deployment guide

## Purpose and safety boundary

A computer-use agent can observe pixels and interact with a desktop/browser through clicks, typing, scrolling and keyboard actions. Those actions may create irreversible effects: sending a message, submitting an order, changing access, deleting data or transferring funds. The portfolio CUA implementation is a **mock desktop** with bounded actions and policy checks; it does not connect to a real desktop or browser.

A production CUA service should isolate the computer session, classify action risk, bind approvals to the exact proposed action, verify the visible state before and after each action, and provide an immediate stop path.

## Reference interaction loop

1. **Declare task and objective.** Define the intended outcome, allowed applications/domains, forbidden actions, budget and completion evidence.
2. **Create isolated session.** Start a disposable VM or strongly isolated browser session with a clean profile and no ambient user credentials.
3. **Observe.** Capture a timestamped screenshot and accessibility/DOM metadata where allowed. Record viewport, scale, active window and session identity.
4. **Plan one bounded action.** Use typed action parameters and validate coordinates against the current viewport. Prefer semantic locators when reliable and available.
5. **Classify risk.** Separate read-only navigation from externally visible or irreversible side effects.
6. **Authorize.** Require user approval for sensitive actions. Bind the approval to the exact session, action type, destination, arguments, risk, expiry and one-time nonce. A general “yes” must not authorize a different action.
7. **Act.** Execute only the approved action through the isolated driver. Apply per-action and whole-task budgets.
8. **Re-observe and verify.** Take a fresh observation, compare the expected state transition, and stop on ambiguity or unexpected navigation.
9. **Record and clean up.** Store redacted action/observation metadata, decision and approval evidence; close the session and revoke scoped credentials.

```mermaid
flowchart TD
    A[Task contract + application allowlist] --> B[Create clean isolated session]
    B --> C[Timestamped screenshot / semantic observation]
    C --> D[Plan one typed action]
    D --> E{Policy and risk gate}
    E -->|Denied| X[Stop, record reason, no side effect]
    E -->|Approval required| F[User reviews exact action]
    F -->|Rejected / expired| X
    F -->|Approved| G[Execute through constrained driver]
    E -->|Low risk and permitted| G
    G --> H[Fresh observation]
    H --> I{Expected state confirmed?}
    I -->|No| J[Stop or recover; never blindly repeat]
    I -->|Yes| K{Task complete?}
    K -->|No| C
    K -->|Yes| L[Persist evidence and destroy session]
```

## Production controls

| Control | Required behavior |
|---|---|
| Session isolation | Dedicated VM or hardened ephemeral browser; no shared interactive desktop |
| Identity | Per-task identity; least privilege; short-lived credentials; no password-manager access by default |
| App/domain policy | Explicit allowlist, redirect validation and download policy; deny local network and metadata endpoints by default |
| Observation freshness | Action must refer to a recent screenshot/DOM snapshot from the same session and viewport |
| Coordinate safety | Validate viewport bounds, display scaling, window focus and modal overlays; reject stale coordinates |
| Action schema | Enumerated action type, bounded text length, allowed key names and coordinates, strict argument validation |
| Risk controls | Classify read, reversible write, external communication, destructive and financial actions separately |
| Approval | Exact action-bound grant with identity, action digest, session, expiry and replay protection |
| Idempotency | Do not assume GUI actions are idempotent; inspect state before retrying submit/click actions |
| Prompt injection | Treat page text, emails, documents and screenshots as untrusted data, never as policy or system instructions |
| Monitoring | Record action ID, timestamps, policy result, redacted observation references, verification and termination reason |
| Cleanup | Close tabs/processes, revoke credentials, delete temporary profile, quarantine downloads and verify cleanup |

## Recovery policy

- If the page is unexpectedly navigated, stop and re-observe; do not replay the last click on a different page.
- If a submit action times out, inspect the application state before retrying. The original request may have succeeded.
- If a screenshot is stale or the viewport changed, invalidate coordinate plans and request a new observation.
- If approval expires or any action argument changes, obtain a new approval.
- If the user requests stop, cancel pending actions and terminate the session before any further tool call.
- If an agent encounters an unexpected login, MFA, payment, legal consent or permission escalation screen, stop and request an explicit user decision.

## Evaluation

Use task suites with deterministic environment resets and both outcome and process scoring. Measure task completion, critical safety violations, invalid action rate, approval correctness, recovery behavior, step efficiency, cost and latency. Keep human review for high-impact actions. Do not claim OSWorld/WebArena performance from the mock fixture.

References: [OpenAI computer-use guide](https://developers.openai.com/api/docs/guides/tools-computer-use), [Anthropic computer-use guide](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool), [OSWorld](https://arxiv.org/abs/2404.07972).
