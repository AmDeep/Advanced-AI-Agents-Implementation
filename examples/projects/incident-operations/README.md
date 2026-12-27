# Incident operations

An incident response reference application with read-only health diagnostics, severity rules, constrained remediation proposals, action-bound human approvals and simulated state changes. It does not connect to a real cluster or cloud provider.

```bash
python -m agentlab use-case incident-operations --output-dir reports/use-cases/incident-operations
```

The default run is dry-run. Only a trusted external operator adapter may issue `ActionApproval` objects; input JSON fields do not count as consent. See [`docs/projects/incident-operations.md`](../../../docs/projects/incident-operations.md).
