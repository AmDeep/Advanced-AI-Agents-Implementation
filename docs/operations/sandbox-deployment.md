# Secure execution deployment guide

## Purpose and trust boundary

The portfolio's `ProcessSandbox` is a deterministic teaching harness. It provides a timeout, a bounded captured-output contract, a temporary working directory, and best-effort process limits on supported POSIX systems. It is **not** a security boundary for hostile or multi-tenant code. A child process may inherit ambient OS authority, and a process boundary is not equivalent to a kernel isolation boundary.

Use a dedicated execution service for generated code, browser downloads, package installation, untrusted repositories, or user-supplied scripts. Keep the model/agent control plane separate from the data plane that executes tools and code.

## Deployment tiers

| Tier | Suitable use | Security posture | Not suitable for |
|---|---|---|---|
| In-process validator | Schema validation and pure deterministic functions | No untrusted code | Any model-generated code execution |
| Local subprocess harness | Trusted portfolio examples and developer tests | Timeout/output limits; best-effort resource limits | Hostile code or tenant isolation |
| Hardened container runtime | Low/medium-risk ephemeral tasks where host configuration is reviewed | Namespaces, cgroups, seccomp/AppArmor/SELinux, read-only root and no network by default | Treating Docker alone as a complete VM boundary |
| gVisor (`runsc`) | Stronger syscall mediation for container workloads | Application-kernel isolation model; validate compatibility and operational posture | Assuming the runtime is installed or configured by this repository |
| Firecracker microVM | High-risk multi-tenant execution with a dedicated worker boundary | Hardware-virtualized microVM boundary with a minimal guest | Unrestricted egress, shared credentials or unreviewed host configuration |
| Managed ephemeral sandbox | Teams that need a managed isolation product | Depends on provider configuration, tenancy and policy | Assuming provider isolation removes the need for authorization and data controls |

References: [gVisor architecture](https://gvisor.dev/docs/architecture_guide/intro/), [Firecracker design](https://github.com/firecracker-microvm/firecracker/blob/main/docs/design.md), [E2B documentation](https://docs.e2b.dev/).

## Hardened container example

This example assumes Docker has already been configured with the `runsc` runtime. It is a starting point for a reviewed deployment, not a portable guarantee of security:

```bash
docker run --rm \
  --runtime=runsc \
  --network=none \
  --read-only \
  --cap-drop=all \
  --security-opt=no-new-privileges:true \
  --pids-limit=64 \
  --memory=512m \
  --cpus=1 \
  --tmpfs=/tmp:rw,noexec,nosuid,nodev,size=64m \
  --user=65532:65532 \
  --workdir=/workspace \
  --mount type=bind,src="$PWD/task-input",dst=/workspace/input,readonly \
  agent-task-image:immutable
```

Operational requirements:

1. Use an immutable image digest, not a mutable `latest` tag.
2. Do not mount the Docker socket, host home directory, cloud credentials, SSH agent, package-manager credentials or production volumes.
3. Keep network egress disabled unless a task has an explicit destination and byte/time budget. Use an egress proxy with DNS and hostname policy when access is needed.
4. Use per-task ephemeral volumes and destroy them after artifact export.
5. Apply CPU, memory, process, file-size, disk, wall-clock, stdout/stderr and concurrency quotas.
6. Run as a non-root UID, drop capabilities, use read-only filesystem, and apply seccomp plus AppArmor/SELinux policies.
7. Keep secrets in a broker outside the sandbox. Issue short-lived, narrowly scoped capabilities only after policy approval.
8. Scan artifacts before promotion; never copy arbitrary workspace files into trusted build or release contexts.
9. Capture image digest, kernel/runtime version, limits, policy version, task ID, exit code, resource usage and artifact hashes.
10. Run red-team tests for path traversal, symlink escapes, fork bombs, memory exhaustion, DNS rebinding, metadata-service access and secret exfiltration.

## Worker lifecycle

```mermaid
sequenceDiagram
    participant C as Control plane
    participant P as Policy / approval
    participant W as Ephemeral worker
    participant A as Artifact quarantine
    C->>P: Request execution + declared capabilities
    P->>P: Validate tenant, tool, args, risk and budget
    P-->>C: Narrow execution grant
    C->>W: Start worker from pinned image
    W->>W: Execute under CPU/memory/time/egress quotas
    W-->>A: Export bounded artifacts + execution metadata
    A->>A: Scan, hash, validate schema and policy
    A-->>C: Accept or quarantine artifacts
    C->>W: Destroy worker and ephemeral storage
```

## Failure handling

- **Worker timeout:** terminate the whole cgroup/VM, not only the immediate Python process; mark the task timed out and preserve bounded diagnostics.
- **Worker crash:** treat artifact status as unknown until the worker manager confirms cleanup; do not assume a partially written artifact is complete.
- **Artifact scan failure:** quarantine; never promote by default.
- **Network policy violation:** terminate and emit a security event with destination metadata, not secret payloads.
- **Quota exhaustion:** classify separately from task logic errors so retry policy does not repeat a deterministic resource overrun indefinitely.

## Evidence and production gap

The included `sandbox` demo validates the local harness contract and is useful for unit tests. It does not launch Docker, gVisor, Firecracker or a managed sandbox. The production runbook must identify the actual runtime, host hardening, tenant boundary, network policy, artifact scanner, cleanup controller and incident owner before enabling untrusted execution.
