"""Verify topic project run summaries, JSONL event sequences and SHA-256 manifests."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def verify_run(path: Path) -> list[str]:
    issues: list[str] = []
    summary_path = path / "run_summary.json"
    manifest_path = path / "artifact_manifest.json"
    for required in (summary_path, manifest_path, path / "events.jsonl", path / "workflow.json", path / "acceptance.json"):
        if not required.is_file():
            issues.append(f"{path}: missing {required.name}")
    if issues:
        return issues
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [f"{path}: malformed summary or manifest: {exc}"]
    if summary.get("status") != "passed":
        issues.append(f"{path}: status is {summary.get('status')!r}")
    if not summary.get("event_chain", {}).get("valid"):
        issues.append(f"{path}: event chain not marked valid")
    if summary.get("run_id") != manifest.get("run_id"):
        issues.append(f"{path}: run ID differs between summary and manifest")
    seen = set()
    for entry in manifest.get("artifacts", []):
        relative = entry.get("path")
        if not isinstance(relative, str) or relative in seen:
            issues.append(f"{path}: invalid or duplicate manifest path {relative!r}")
            continue
        seen.add(relative)
        item = (path / relative).resolve()
        try:
            item.relative_to(path.resolve())
        except ValueError:
            issues.append(f"{path}: manifest path escapes artifact directory: {relative}")
            continue
        if not item.is_file():
            issues.append(f"{path}: missing manifest artifact {relative}")
            continue
        raw = item.read_bytes()
        if len(raw) != entry.get("size_bytes") or hashlib.sha256(raw).hexdigest() != entry.get("sha256"):
            issues.append(f"{path}: hash/size mismatch for {relative}")
    event_lines = [line for line in (path / "events.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    for expected, line in enumerate(event_lines, start=1):
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(f"{path}: malformed event line {expected}: {exc}")
            continue
        if event.get("workflow_id") != summary.get("run_id"):
            issues.append(f"{path}: event {expected} has mismatched workflow ID")
    if len(event_lines) != summary.get("event_chain", {}).get("event_count"):
        issues.append(f"{path}: event line count differs from journal summary")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="root directory containing one directory per project")
    args = parser.parse_args()
    root = args.root.resolve()
    expected = {
        "agent-swarms", "persistent-agents", "formal-verification", "graders-meta-verification",
        "computer-use-agents", "cross-session-a2a", "agent-sandboxes", "test-time-compute",
        "agent-evals-trajectories", "rlvr-grpo-prm", "continual-learning", "software-factories",
        "harness-engineering", "spec-driven-engineering", "graph-loop-engineering",
        "self-improving-memory", "long-horizon-reliability", "context-engineering", "model-token-routing",
    }
    actual = {item.name for item in root.iterdir() if item.is_dir()} if root.is_dir() else set()
    issues = [f"missing project directories: {sorted(expected - actual)}"] if expected - actual else []
    if actual - expected:
        issues.append(f"unexpected project directories: {sorted(actual - expected)}")
    for slug in sorted(expected & actual):
        issues.extend(verify_run(root / slug))
    try:
        root_label = root.relative_to(REPOSITORY_ROOT).as_posix()
    except ValueError:
        # Verification output is portable even when a caller supplies an external
        # fixture directory; its absolute machine path is not useful evidence.
        root_label = f"external-fixtures/{root.name}"
    payload = {"root": root_label, "project_count": len(actual), "issues": issues, "passed": not issues}
    print(json.dumps(payload, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
