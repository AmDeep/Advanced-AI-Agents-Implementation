# Container deployment reference

This is a hardened **local development/reference deployment**, not a production-ready multi-tenant service. It demonstrates a non-root user, read-only container filesystem, restricted Linux capabilities, no-new-privileges, persistent data volume, loopback-only host publication and an environment-injected bearer token.

## Build and run

```bash
export AGENTLAB_CONTROL_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
docker compose -f deploy/docker-compose.yml up --build -d
docker compose -f deploy/docker-compose.yml ps
```

Check liveness:

```bash
curl --fail http://127.0.0.1:8765/healthz
```

Call an authenticated endpoint:

```bash
curl --fail \
  -H "Authorization: Bearer $AGENTLAB_CONTROL_TOKEN" \
  http://127.0.0.1:8765/v1/projects
```

Stop without deleting persisted data:

```bash
docker compose -f deploy/docker-compose.yml down
```

To deliberately delete the local SQLite state, use `docker compose -f deploy/docker-compose.yml down --volumes`. This is destructive.

## Operational controls and known gaps

- The compose file binds the host port to `127.0.0.1`; change that only after adding TLS termination and a deliberate network access policy.
- The API uses one shared bearer token, in-memory rate limiting and synchronous in-process execution. It is not a tenant-aware worker platform.
- The container does not claim network isolation: outbound egress is not denied by this compose file. Do not run untrusted generated code inside this API container.
- The health check only calls `/healthz`; add a readiness check for storage, queue and worker dependencies when those components exist.
- A named volume persists local run artifacts. Back it up consistently and test restore; do not assume the volume itself is a backup.
- Use a secret manager in production. Compose environment interpolation is a local convenience, not a high-assurance secret distribution mechanism.
- Pin base images by digest, generate an SBOM, scan dependencies and images, sign images, and define upgrade/rollback procedures before production deployment.
- Put a reverse proxy or API gateway in front of the service for TLS, identity integration, per-user authorization, request limits and centralized audit logging.

## Verify deployment config

Run `docker compose -f deploy/docker-compose.yml config` to validate the Compose syntax after setting the required token. Build and run the image only in an environment with Docker available; this repository's offline Python test suite does not imply a container image was built during release validation.
