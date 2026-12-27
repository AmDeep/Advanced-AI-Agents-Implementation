# 07. Agent sandboxes

![Executable workflow DAG](../figures/topics/agent-sandboxes.png)

[Open SVG](../figures/topics/agent-sandboxes.svg) · [Editable Graphviz source](../figures/topics/agent-sandboxes.dot)

## Problem
An agent that can execute code can also consume unbounded CPU, memory, file space, or output; inspect local secrets; spawn child processes; or use the network. A timeout alone is not a security boundary.

## Implementation
`ProcessSandbox` executes a snippet in a fresh temporary directory using the current interpreter in isolated/no-site mode, a minimal environment, a process group, bounded source/output sizes, and a wall-clock timeout. On POSIX it additionally applies best-effort CPU, address-space, file-size, and file-descriptor limits with `resource.setrlimit`. It kills the process group on timeout and reports whether OS limits were applied.

## Run

```bash
python -m agentlab demo sandbox
```

## Failure and containment tests
The suite checks normal execution, infinite-loop timeout, bounded output, and source-size rejection. Inspect `timed_out`, `returncode`, `stderr`, and `resource_limits_applied` rather than treating any process result as success.

## Security boundary
This is still **not a hardened sandbox**. It does not disable network access, mediate syscalls, prevent every filesystem access, guarantee memory caps on every platform, or contain all kernel-level attacks. The POSIX resource limits are best effort. Never run hostile or untrusted model-generated code in this runner with secrets or access to user data.

## Production extension
Use ephemeral non-root containers or microVMs, read-only base images, per-job disposable filesystems, seccomp/AppArmor/SELinux, network egress denial by default, CPU/memory/PID quotas, disk quotas, secretless execution, signed images, and teardown verification. Consider a dedicated execution service separated from the agent control plane.

## References
- [OpenAI computer-use safety guidance](https://developers.openai.com/api/docs/guides/tools-computer-use) reinforces isolated environments and bounded execution.
- [SWE-agent](https://arxiv.org/abs/2405.15793) illustrates the need for a controlled agent-computer interface.


## Research anchors and runnable lab

The end-to-end scenario for this topic is [`07-agent-sandboxes/README.md`](../../examples/topic-labs/07-agent-sandboxes/README.md). Its [`scenario.json`](../../examples/topic-labs/07-agent-sandboxes/scenario.json) is the executable acceptance contract. Run it from the repository root with:

```bash
python -m agentlab topic-lab agent-sandboxes --output-dir reports/topic-labs/agent-sandboxes
```

Primary references:
- [1](https://gvisor.dev/docs/architecture_guide/intro/)
- [2](https://github.com/firecracker-microvm/firecracker/blob/main/docs/design.md)
- [3](https://docs.e2b.dev/)

The local lab is a deterministic adaptation. Read [`the source catalog`](../research/source-catalog.md) for the specific concepts adapted, version caveats and non-claims.
