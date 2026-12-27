# Security Threat Model

## Scope and assumptions

Agent Systems Lab is a learning and portfolio repository. Its safety controls are meant to make boundaries visible and testable; they are not a formal security certification. The default workflow uses synthetic local data, deterministic handlers, no network inference, no real desktop, and no real external side effects.

## Assets to protect

- API credentials, session tokens, and provider configuration.
- User, customer, and project data supplied to model providers or tools.
- Local memory databases, traces, checkpoint state, and generated artifacts.
- Filesystem and process privileges of the host running the agents.
- Accounts and external systems reachable through a real CUA or tool adapter.
- Integrity of evaluation datasets, expected answers, results, and manifests.

## Trust boundaries

| Boundary | Untrusted input | Primary control in this repository | Residual risk |
|---|---|---|---|
| Model provider | Generated text, tool plans, model output | Provider interface; no automatic execution of generated code | Provider output may be wrong or manipulative |
| Tool registry | Tool name and JSON arguments | Explicit registration, allowlist, type/schema check, approval gate | Handler itself is trusted code; policy lives in-process |
| Memory | Historical messages and retrieved facts | Explicit session ID; candidate fact requires review | Prompt injection in retrieved content; retention policy is local |
| A2A queue | Agent messages and retries | Message ID, lease owner, attempt count, DLQ | At-least-once delivery; malicious authorized producer |
| CUA | Page text, actions, target identifiers | Mock-only desktop, strict schema, target allowlist, step caps | Does not protect a real browser or operating system |
| Sandbox | Python source and process output | Timeout, temporary workspace, bounded pipe capture; POSIX rlimits | No syscall mediation, network denial, or full kernel isolation |
| Factory | Generated files and tests | Relative-path validation, AST compile, bounded test timeout | Build code is trusted input; not safe for hostile code |
| Reports | Tool/model text and artifacts | Secret redaction, atomic JSON writes, SHA-256 manifest | Redaction is heuristic; hashes do not prove truth or authenticity |

## Threats and mitigations

### Prompt injection and untrusted retrieved text

Treat browser content, repository files, messages, memory, and tool outputs as data, not instructions. Separate policy from retrieved text, preserve provenance, and require explicit allowlisted tools. Never allow a retrieved instruction to broaden permissions.

### Tool misuse and confused deputy

Bind each tool to an explicit schema and least-privilege identity. Unknown tools are denied. Risky actions require explicit approval. High-risk local tools use an HMAC approval grant bound to the exact canonical tool name and arguments, with an expiry. The grant issuer is still an application trust boundary; production tools must additionally authorize server-side on every call and obtain real human approval through a trusted interface, not rely on a prompt or local in-process token.

### Credential exposure

Use secret managers or environment variables. Do not commit `.env`, keys, request headers, or private tokens. Redact logs as a last resort, not as the primary credential control. Rotate any credential pasted into chat, logs, terminals, tickets, or code. Run `python scripts/check_secrets.py` before packaging.

### Memory poisoning and privacy leakage

Keep memory scoped by tenant/user/session, enforce TTL and deletion, label source provenance, and prevent automatic elevation of low-confidence memories. The local learner requires review before semantic promotion. The sample SQLite database is not encrypted at rest.

### Replay and duplicate delivery

Use idempotency keys tied to stable business operation IDs and verify that keys cannot be reused with different payloads. A2A queue delivery is at-least-once; external side effects need a transactional outbox/inbox or destination idempotency. Dead-letter messages require operator review.

### Resource exhaustion

Bound token budgets, tool calls, steps, concurrency, wall-clock time, process CPU, memory where available, and captured output. Production systems also need per-user rate limiting, global capacity controls, queue depth limits, circuit breakers, and provider spend alarms.

### Artifact tampering

Manifests provide content hashes to detect changes after a run. For stronger supply-chain integrity, sign manifests, store artifacts in immutable storage, protect CI credentials, pin dependencies, and attest build provenance.

## Required controls before real-world deployment

- Run model-generated code only in a hardened sandbox or isolated ephemeral VM with no default credentials and controlled egress.
- Use dedicated least-privilege service identities and server-enforced authorization.
- Require human approval for irreversible, financial, privacy-sensitive, or externally visible actions.
- Add tenant boundaries, encryption at rest/in transit, secure deletion, retention controls, and access audit.
- Add centralized secrets management and short-lived credentials.
- Add structured redacted logging, monitoring, incident response, and kill switches.
- Red-team prompt injection, tool schema confusion, race conditions, replay, and data exfiltration.

## Incident response checklist

1. Stop or disable the affected agent/tool route.
2. Revoke exposed credentials and rotate dependent secrets.
3. Preserve run IDs, traces, tool audit events, and artifact hashes without copying sensitive payloads into public tickets.
4. Identify tenant/data scope and side effects already performed.
5. Reconcile external state using idempotency IDs and business records.
6. Patch, add a regression test, review policy, and re-enable gradually.
