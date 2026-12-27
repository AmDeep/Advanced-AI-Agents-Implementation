"""Verify each artifact listed in an end-to-end run manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    root = args.run_dir.resolve()
    manifest_path = root / "artifact_manifest.json"
    summary_path = root / "run_summary.json"
    if not manifest_path.is_file() or not summary_path.is_file():
        parser.error("run directory must contain artifact_manifest.json and run_summary.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for entry in manifest.get("artifacts", []):
        relative = Path(entry["path"])
        candidate = (root / relative).resolve()
        if root not in candidate.parents or not candidate.is_file():
            errors.append(f"missing or unsafe artifact path: {relative}")
            continue
        if candidate.stat().st_size != entry["size_bytes"]:
            errors.append(f"size mismatch: {relative}")
        if sha256(candidate) != entry["sha256"]:
            errors.append(f"hash mismatch: {relative}")
    if summary.get("status") != "passed":
        errors.append(f"workflow status is {summary.get('status')!r}")
    print(json.dumps({"run_id": manifest.get("run_id"), "artifacts_checked": len(manifest.get("artifacts", [])), "passed": not errors, "errors": errors}, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
