"""Verify topic-lab output manifests, acceptance contracts and lifecycle traces."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from agentlab.trajectory_audit import audit_trajectory  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=ROOT / "reports/topic-labs/reference-run")
    args = parser.parse_args()
    base = args.path
    index_path = base / "index.json"
    if not index_path.is_file():
        raise SystemExit(f"topic lab suite index not found: {index_path}")
    suite = json.loads(index_path.read_text(encoding="utf-8"))
    issues: list[str] = []
    checked_files = 0
    checked_traces = 0
    for row in suite.get("results", []):
        if row.get("status") != "passed":
            issues.append(f"{row.get('slug')}: suite result status is not passed")
            continue
        folder = base / row["slug"]
        manifest_path = folder / "artifact_manifest.json"
        if not manifest_path.is_file():
            issues.append(f"{row['slug']}: missing artifact manifest")
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("files", []):
            artifact = folder / entry["path"]
            if not artifact.is_file():
                issues.append(f"{row['slug']}: missing {entry['path']}")
                continue
            content = artifact.read_bytes()
            if hashlib.sha256(content).hexdigest() != entry["sha256"]:
                issues.append(f"{row['slug']}: checksum mismatch for {entry['path']}")
            if len(content) != entry["size_bytes"]:
                issues.append(f"{row['slug']}: size mismatch for {entry['path']}")
            checked_files += 1
        acceptance = json.loads((folder / "acceptance.json").read_text(encoding="utf-8"))
        if not acceptance.get("passed") or acceptance.get("passed_count") != acceptance.get("total_count"):
            issues.append(f"{row['slug']}: acceptance criteria did not all pass")
        trace = audit_trajectory(folder / "events.jsonl")
        checked_traces += 1
        if not trace.passed or not trace.completed:
            issues.append(f"{row['slug']}: invalid lifecycle trace: {[issue.code for issue in trace.issues]}")
    expected = suite.get("lab_count")
    if expected != 19 or suite.get("passed") != 19 or suite.get("failed") != 0:
        issues.append(f"suite summary must be 19/19, got {suite.get('passed')}/{expected}")
    report = {
        "suite": str(base), "labs_expected": 19, "labs_seen": len(suite.get("results", [])),
        "files_checked": checked_files, "traces_checked": checked_traces,
        "issues": issues, "passed": not issues,
    }
    print(json.dumps(report, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
