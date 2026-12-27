# Optional local control plane

Install the extra and configure a high-entropy bearer token before launching:

```bash
python -m pip install -e '.[server]'
# Generate a local development token with: python -c "import secrets; print(secrets.token_urlsafe(32))"
export AGENTLAB_CONTROL_TOKEN='replace-with-generated-token'
python -m agentlab serve --host 127.0.0.1 --port 8765
```

Endpoints:

| Method | Path | Authentication | Description |
|---|---|---|---|
| GET | `/healthz` | none | Liveness only |
| GET | `/v1/projects` | Bearer | List registered topic projects |
| POST | `/v1/runs` | Bearer | Synchronously execute one project |
| GET | `/v1/runs` | Bearer | Paginated run index (up to 100 records) |
| GET | `/v1/runs/{run_id}` | Bearer | Read durable local run index record |
| GET | `/v1/runs/{run_id}/events` | Bearer | Read JSONL workflow events |

Example:

```bash
curl -H "Authorization: Bearer $AGENTLAB_CONTROL_TOKEN" http://127.0.0.1:8765/v1/projects
curl -X POST -H "Authorization: Bearer $AGENTLAB_CONTROL_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"project_slug":"agent-swarms","timeout_seconds":45}' \
  http://127.0.0.1:8765/v1/runs
```

## Limitations

This is an authenticated single-process development API. Runs execute synchronously in the request process. The rate limiter is in-memory and per process; the bearer token is a single shared secret; the liveness route does not verify all downstream dependencies. Do not expose it to the public internet. Before production, add a proper identity provider, per-user RBAC, durable job queue/worker pool, distributed rate limit, request/response size limits, audit export, TLS termination, secret management, tenant isolation, cancellation, quotas, artifact authorization, migration strategy and health/readiness checks. The API intentionally does not expose an endpoint that mints tool approvals.
