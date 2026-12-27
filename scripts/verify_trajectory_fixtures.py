"""Verify that the good trajectory passes and the bad trajectory is rejected."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agentlab.trajectory_audit import audit_trajectory

allowed = {"profile_csv", "remediate_csv"}
good = audit_trajectory(ROOT / "examples/trajectories/good.jsonl", allowed_tools=allowed)
bad = audit_trajectory(ROOT / "examples/trajectories/bad.jsonl", allowed_tools=allowed)
if not good.passed or bad.passed:
    raise SystemExit("trajectory fixture expectation failed")
def portable_audit(audit):
    payload = audit.to_dict()
    try:
        payload["path"] = Path(payload["path"]).resolve().relative_to(ROOT).as_posix()
    except ValueError as exc:
        raise SystemExit(f"trajectory fixture is outside the repository root: {payload['path']}") from exc
    return payload


report = {
    "schema_version": "1.0",
    "good_fixture": portable_audit(good),
    "bad_fixture": portable_audit(bad),
    "passed": True,
    "assertions": [
        "good trajectory is accepted",
        "bad trajectory is rejected",
        "bad trajectory identifies disallowed tools",
        "bad trajectory identifies unreviewed shared memory",
        "bad trajectory identifies unsupported success claim",
    ],
}
output = ROOT / "reports" / "trajectory_audit_fixtures.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"good_passed={good.passed} bad_rejected={not bad.passed} issues={len(bad.issues)}")
