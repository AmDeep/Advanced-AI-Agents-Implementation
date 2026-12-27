# Deployment and Runtime Guidance

## Supported reference modes

### Local developer mode

```bash
python -m venv .venv
# activate the environment
python -m pip install -e .
python -m unittest discover -s tests -v
python -m agentlab demo all
```

### Optional Groq provider

```bash
python -m pip install -e '.[groq]'
# Set GROQ_API_KEY in your shell or secret manager; do not write it to a file tracked by git.
python -m agentlab groq-smoke-test
```

A live provider request depends on current DNS/network access, valid credentials, model availability, account limits, and current provider API behavior. The offline test suite intentionally does not make network calls.

### Containerized demonstration

Build and run the container:

```bash
docker build -t agent-systems-lab:local .
docker run --rm agent-systems-lab:local
```

The container is a packaging convenience for trusted examples. It is not a hardened sandbox for running arbitrary agent-generated code. See the dedicated [sandbox deployment guide](sandbox-deployment.md) and [CUA deployment guide](cua-deployment.md) before deploying untrusted code or connecting to real user sessions. Do not mount secrets or production volumes into an untrusted agent container. Production deployments should use a non-root runtime, read-only root filesystem where practical, dropped Linux capabilities, seccomp/AppArmor, isolated networks, explicit CPU/memory limits, and an ephemeral writable workspace.

## Production architecture changes required

- Replace SQLite with a managed transactional store and durable queue where multi-host concurrency is required.
- Add tenant identity and server-side authorization to every memory and tool operation.
- Use a remote workflow engine for durable execution and recovery.
- Run code execution in isolated ephemeral workers with restricted egress and no ambient credentials.
- Use provider-specific tokenizers, model metadata, health checks, pricing, and rate-limit handling.
- Add centralized observability, privacy filtering, alerting, cost controls, and incident response.
- Sign release manifests and pin runtime/development dependencies using a reviewed lockfile.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `GROQ_API_KEY` | Only for live Groq calls | Provider credential |
| `AGENTLAB_GROQ_MODEL` | No | Model override |
| `PYTHONPATH` | No | Used by some local sample/test commands |

Never bake credentials into Docker layers or CI artifacts.
