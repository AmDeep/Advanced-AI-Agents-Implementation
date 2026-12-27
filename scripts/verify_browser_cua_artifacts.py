#!/usr/bin/env python3
"""Verify successful and policy-denied browser CUA evidence bundles."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def verify_bundle(root: Path) -> dict[str, Any]:
    from agentlab.software_factory.artifacts import ArtifactManifest

    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}
    result = read_json(root / "result.json")
    runtime = result.get("runtime", {})
    actions = json.loads((root / "actions.json").read_text(encoding="utf-8"))
    observations = json.loads((root / "observations.json").read_text(encoding="utf-8"))
    trajectory = [json.loads(line) for line in (root / "trajectory.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    manifest = ArtifactManifest.verify(root)
    checks["manifest_valid"] = bool(manifest["passed"])
    checks["ephemeral_context"] = runtime.get("context_is_ephemeral") is True
    checks["network_disabled"] = runtime.get("external_network_enabled") is False
    checks["no_persistent_browser_state"] = runtime.get("storage_state_counts") == {"cookies": 0, "origins": 0}
    checks["action_values_redacted"] = all(item.get("value") in (None, "[REDACTED]") for item in actions)
    checks["trajectory_has_terminal_event"] = bool(trajectory) and trajectory[-1].get("event_type") in {
        "postcondition-checked", "run-failed"
    }
    details.update({"manifest": manifest, "action_count": len(actions), "observation_count": len(observations),
                    "trajectory_events": len(trajectory), "result_status": result.get("status")})
    return {"checks": checks, "details": details, "passed": sum(checks.values()), "total": len(checks)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--success", type=Path, default=ROOT / "reports/use-cases/browser-cua/v0.12.0-reference")
    parser.add_argument("--rejection", type=Path, default=ROOT / "reports/use-cases/browser-cua/policy-rejection-v0.12.0")
    args = parser.parse_args()

    reports = {}
    try:
        success = verify_bundle(args.success.resolve())
        rejection = verify_bundle(args.rejection.resolve())
        success_result = read_json(args.success / "result.json")
        rejected_result = read_json(args.rejection / "result.json")
        success_checks = {
            "success_completed": success_result.get("status") == "completed",
            "success_postcondition": success_result.get("postcondition_passed") is True,
            "two_actions_executed": success_result.get("action_count") == 2,
            "three_observations": success_result.get("observation_count") == 3,
        }
        rejection_trace = [json.loads(line) for line in (args.rejection / "trajectory.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        rejection_checks = {
            "unsafe_action_rejected": rejected_result.get("status") == "failed",
            "rejected_before_action": rejected_result.get("action_count") == 0,
            "correct_policy_error": rejected_result.get("error", {}).get("type") == "BrowserPolicyError",
            "failure_event_recorded": bool(rejection_trace) and rejection_trace[-1].get("event_type") == "run-failed",
        }
        reports = {"success": success, "success_acceptance": success_checks,
                   "policy_rejection": rejection, "rejection_acceptance": rejection_checks}
        all_checks = [*success["checks"].values(), *rejection["checks"].values(),
                      *success_checks.values(), *rejection_checks.values()]
        passed = sum(all_checks)
        output = {"status": "passed" if passed == len(all_checks) else "failed",
                  "passed": passed, "total": len(all_checks), "reports": reports}
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        output = {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "reports": reports}
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if output["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
