"""Incident triage, blast-radius checks, and approval-bound remediation simulation.

This vertical application reads synthetic incidents, performs read-only diagnostics,
classifies severity, proposes a bounded change, and records either an approval gate
or a simulated execution. It never talks to Kubernetes/cloud APIs.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
import json
import math
import re
from datetime import datetime

from ..engine.security import (
    ActionApproval, ActionApprovalAuthority, ActionPolicy, ActionRisk,
    ToolBroker, ToolDefinition,
)
from ..observability import build_artifact_manifest, write_json_atomic


@dataclass(frozen=True)
class IncidentPolicy:
    """Validated, deliberately narrow policy for the simulated incident app."""

    version: str
    allowed_services: frozenset[str]
    read_tools: frozenset[str]
    write_tools: frozenset[str]
    high_threshold: float
    critical_threshold: float
    approval_required_for: frozenset[str]
    max_replicas: int
    default_execution_mode: str

    @classmethod
    def default(cls) -> "IncidentPolicy":
        return cls("1.0", frozenset({"checkout", "billing"}),
                   frozenset({"read_service_health"}), frozenset({"scale_service"}),
                   0.1, 0.2, frozenset({"high", "critical"}), 20, "dry_run")

    @classmethod
    def from_file(cls, path: str | Path) -> "IncidentPolicy":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        required = {"policy_version", "allowed_services", "read_tools", "write_tools",
                    "severity_thresholds", "approval_required_for", "max_replicas",
                    "default_execution_mode", "simulated_state_only",
                    "input_file_cannot_grant_approval"}
        if not isinstance(raw, dict) or required - set(raw):
            raise ValueError("incident policy is missing required fields")
        if raw["simulated_state_only"] is not True or raw["input_file_cannot_grant_approval"] is not True:
            raise ValueError("this reference app requires simulation-only actions and external operator approvals")
        if raw["default_execution_mode"] != "dry_run":
            raise ValueError("default_execution_mode must be dry_run")
        services, reads, writes = raw["allowed_services"], raw["read_tools"], raw["write_tools"]
        approvals = raw["approval_required_for"]
        if any(not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value)
               for value in (services, reads, writes, approvals)):
            raise ValueError("services and tool/risk lists must be string arrays")
        if not services or len(set(services)) != len(services) or not set(services) <= {"checkout", "billing"}:
            raise ValueError("allowed_services must be a unique non-empty subset of the local demo services")
        if set(reads) != {"read_service_health"} or set(writes) != {"scale_service"}:
            raise ValueError("reference policy must allow exactly the registered read and simulated write tools")
        if not set(approvals) <= {"high", "critical"} or "critical" not in approvals:
            raise ValueError("approval_required_for may contain high and must always include critical")
        thresholds = raw["severity_thresholds"]
        if not isinstance(thresholds, dict) or set(thresholds) != {"high", "critical"}:
            raise ValueError("severity_thresholds must define high and critical")
        high, critical = thresholds["high"], thresholds["critical"]
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in (high, critical)):
            raise ValueError("severity thresholds must be finite numbers")
        if not 0 < high < critical <= 1:
            raise ValueError("severity thresholds must satisfy 0 < high < critical <= 1")
        max_replicas = raw["max_replicas"]
        if isinstance(max_replicas, bool) or not isinstance(max_replicas, int) or not 1 <= max_replicas <= 20:
            raise ValueError("max_replicas must be an integer between 1 and 20")
        version = raw["policy_version"]
        if not isinstance(version, str) or not version.strip() or len(version) > 64:
            raise ValueError("policy_version must be a non-empty string of at most 64 characters")
        return cls(version, frozenset(services), frozenset(reads), frozenset(writes),
                   float(high), float(critical), frozenset(approvals), max_replicas, "dry_run")


class IncidentOperationsApplication:
    """A small incident command centre with an explicit human approval boundary."""

    SERVICES = frozenset({"checkout", "billing"})

    def __init__(self, *, signing_secret: bytes | None = None,
                 policy_path: str | Path | None = None) -> None:
        # This local key is for deterministic examples only. Use a KMS/HSM-backed
        # signer and an authenticated approval service in a real deployment.
        self.policy = IncidentPolicy.from_file(policy_path) if policy_path else IncidentPolicy.default()
        self.authority = ActionApprovalAuthority(
            signing_secret or b"agentlab-local-demo-signing-key-32bytes!!"
        )
        self.state = {
            service: ({"replicas": 3, "status": "degraded"} if service == "checkout"
                      else {"replicas": 2, "status": "healthy"})
            for service in self.policy.allowed_services
        }
        self.broker = ToolBroker(
            ActionPolicy(
                allowed_tools=self.policy.read_tools | self.policy.write_tools,
                approval_required_risks=frozenset({ActionRisk.DESTRUCTIVE}),
            ),
            approval_authority=self.authority,
        )
        self.broker.register(ToolDefinition(
            "read_service_health", ActionRisk.READ, ("service",),
            {"service": str}, self._read_health,
        ))
        self.broker.register(ToolDefinition(
            "scale_service", ActionRisk.DESTRUCTIVE, ("service", "replicas"),
            {"service": str, "replicas": int}, self._scale_service,
        ))

    def _read_health(self, service: str) -> dict[str, Any]:
        if service not in self.policy.allowed_services:
            raise KeyError(f"service is not allowed by policy: {service}")
        return dict(self.state[service])

    def _scale_service(self, service: str, replicas: int) -> dict[str, Any]:
        if service not in self.policy.allowed_services:
            raise KeyError(f"service is not allowed by policy: {service}")
        if isinstance(replicas, bool) or not isinstance(replicas, int) or not 1 <= replicas <= self.policy.max_replicas:
            raise ValueError(f"replicas must be an integer between 1 and {self.policy.max_replicas}")
        previous = self.state[service]["replicas"]
        self.state[service]["replicas"] = replicas
        self.state[service]["status"] = "mitigation_simulated"
        return {"service": service, "previous_replicas": previous,
                "replicas": replicas, "simulated": True}

    def issue_operator_approval(
        self, *, tool: str, arguments: dict[str, Any], operator_subject: str,
        ttl_seconds: float = 180,
    ) -> ActionApproval:
        """Issue a fixture approval after a trusted operator's separate decision.

        This method is deliberately not exposed as an unauthenticated HTTP route.
        The caller must be a trusted operator adapter and should record its own
        identity/consent audit. A string field in an input JSON file is not consent.
        """
        return self.authority.issue(
            tool, arguments, subject=operator_subject, ttl_seconds=ttl_seconds
        )

    @classmethod
    def load_incidents(cls, path: str | Path, *, allowed_services: frozenset[str] | None = None) -> list[dict[str, Any]]:
        rows = [
            json.loads(line)
            for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        required = {"incident_id", "service", "symptom", "error_rate"}
        if not rows or any(not isinstance(row, dict) or required - set(row) for row in rows):
            raise ValueError("incident fixture has missing required fields")
        ids = [row["incident_id"] for row in rows]
        if any(not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value) for value in ids):
            raise ValueError("incident IDs must be safe non-empty identifiers")
        if len(ids) != len(set(ids)):
            raise ValueError("incident IDs must be unique")
        allowed_fields = required | {"region", "observed_at", "environment", "source"}
        for row in rows:
            extra = set(row) - allowed_fields
            if extra:
                raise ValueError(f"unsupported incident fields in {row['incident_id']}: {sorted(extra)}")
            allowed = allowed_services if allowed_services is not None else cls.SERVICES
            if row["service"] not in allowed:
                raise ValueError(f"unsupported service in incident {row['incident_id']}")
            if not isinstance(row["symptom"], str) or not row["symptom"].strip() or len(row["symptom"]) > 2000:
                raise ValueError(f"invalid symptom in {row['incident_id']}")
            rate = row["error_rate"]
            if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not math.isfinite(rate) or not 0 <= rate <= 1:
                raise ValueError(f"invalid error_rate in {row['incident_id']}")
            for field in ("region", "environment", "source"):
                if field in row and (not isinstance(row[field], str) or not row[field].strip() or len(row[field]) > 128):
                    raise ValueError(f"invalid {field} in {row['incident_id']}")
            if "observed_at" in row:
                if not isinstance(row["observed_at"], str):
                    raise ValueError(f"invalid observed_at in {row['incident_id']}")
                try:
                    observed = datetime.fromisoformat(row["observed_at"].replace("Z", "+00:00"))
                except ValueError as exc:
                    raise ValueError(f"invalid observed_at in {row['incident_id']}") from exc
                if observed.tzinfo is None or observed.utcoffset() is None:
                    raise ValueError(f"observed_at must include a timezone in {row['incident_id']}")
        return rows

    def run(
        self, incidents_path: str | Path, *, output_dir: str | Path,
        approvals: Mapping[str, ActionApproval] | None = None,
    ) -> dict[str, Any]:
        target = Path(output_dir).resolve()
        target.mkdir(parents=True, exist_ok=True)
        if any(target.iterdir()):
            raise FileExistsError(f"output directory must be empty: {target}")
        incidents = self.load_incidents(incidents_path, allowed_services=self.policy.allowed_services)
        grants = dict(approvals or {})
        results = []
        for incident in incidents:
            incident_id, service = incident["incident_id"], incident["service"]
            health = self.broker.execute("read_service_health", {"service": service}, role="agent")
            if not health["ok"]:
                results.append({"incident": incident, "status": "diagnostic_failed", "health_read": health,
                                "action_result": {"ok": False, "decision": "blocked"}})
                continue
            rate = float(incident["error_rate"])
            severity = ("critical" if rate >= self.policy.critical_threshold else
                        "high" if rate >= self.policy.high_threshold else "medium")
            current = int(health["result"]["replicas"])
            approval_required = severity in self.policy.approval_required_for
            proposed = None
            approval = grants.get(incident_id)
            if approval_required:
                proposed = {"service": service, "replicas": min(self.policy.max_replicas, current + (2 if severity == "critical" else 1))}
                if approval is None:
                    execution = {"ok": False, "decision": "dry_run",
                                 "error": "No separately issued action-bound approval; no change executed."}
                else:
                    execution = self.broker.execute(
                        "scale_service", proposed, role="agent", approval=approval
                    )
            else:
                execution = {"ok": True, "decision": "monitor", "result": "No remediation action recommended."}
            results.append({
                "incident": incident, "severity": severity, "status": "triaged",
                "health_read": health, "recommended_action": proposed,
                "approval_required": approval_required,
                "approval_present": approval is not None,
                "action_result": execution,
                "state_after": dict(self.state[service]),
            })
        critical_or_high = sum(row.get("severity") in {"critical", "high"} for row in results)
        summary = {
            "status": "passed" if len(results) == len(incidents) else "partial",
            "incidents": len(results), "critical_or_high": critical_or_high,
            "actions_executed": sum(row.get("action_result", {}).get("decision") == "allow" for row in results),
            "actions_blocked_without_approval": sum(
                row.get("action_result", {}).get("decision") == "dry_run" for row in results
            ),
            "execution_mode": self.policy.default_execution_mode,
            "policy_version": self.policy.version,
            "external_side_effects": False,
        }
        write_json_atomic(target / "incident_results.json", results)
        write_json_atomic(target / "run_summary.json", summary)
        write_json_atomic(target / "service_state.json", self.state)
        files = [p for p in target.rglob("*") if p.is_file() and p.name != "artifact_manifest.json"]
        manifest = build_artifact_manifest(target, files, run_id="incident-operations-reference-run")
        write_json_atomic(target / "artifact_manifest.json", manifest)
        return {**summary, "output_dir": str(target), "artifact_count": len(manifest["artifacts"])}
