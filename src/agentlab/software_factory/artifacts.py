"""Artifact hashing and release-bundle integrity verification."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .models import GeneratedArtifact


class ArtifactManifest:
    ALGORITHM = "sha256"

    @classmethod
    def build(cls, root: str | Path, *, exclude: frozenset[str] = frozenset({"artifact_manifest.json"})) -> dict[str, Any]:
        target = Path(root).resolve()
        artifacts = []
        for path in sorted(item for item in target.rglob("*") if item.is_file()):
            if path.name in exclude or any(part in {".tmp", ".home", ".pycache", "__pycache__"} for part in path.parts):
                continue
            raw = path.read_bytes()
            artifacts.append({"path": path.relative_to(target).as_posix(), "size_bytes": len(raw),
                              "sha256": hashlib.sha256(raw).hexdigest()})
        return {"algorithm": cls.ALGORITHM, "artifact_count": len(artifacts), "artifacts": artifacts}

    @classmethod
    def verify(cls, root: str | Path, manifest_path: str | Path | None = None) -> dict[str, Any]:
        target = Path(root).resolve()
        path = Path(manifest_path) if manifest_path else target / "artifact_manifest.json"
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return {"passed": False, "error": f"cannot load manifest: {exc}", "checked": 0, "failures": []}
        failures = []
        checked = 0
        for item in manifest.get("artifacts", []):
            rel = item.get("path")
            if not isinstance(rel, str):
                failures.append({"path": rel, "reason": "invalid path record"})
                continue
            candidate = (target / rel).resolve()
            try:
                candidate.relative_to(target)
            except ValueError:
                failures.append({"path": rel, "reason": "path escapes bundle"})
                continue
            if not candidate.is_file():
                failures.append({"path": rel, "reason": "missing"})
                continue
            raw = candidate.read_bytes()
            checked += 1
            digest = hashlib.sha256(raw).hexdigest()
            if digest != item.get("sha256") or len(raw) != item.get("size_bytes"):
                failures.append({"path": rel, "reason": "hash or size mismatch"})
        actual = {item.relative_to(target).as_posix() for item in target.rglob("*") if item.is_file()
                  and item.name != path.name and not any(part in {".tmp", ".home", ".pycache", "__pycache__"} for part in item.parts)}
        expected = {item.get("path") for item in manifest.get("artifacts", []) if isinstance(item.get("path"), str)}
        for rel in sorted(actual - expected):
            failures.append({"path": rel, "reason": "unmanifested file"})
        return {"passed": not failures and checked == len(expected), "checked": checked,
                "expected": len(expected), "failure_count": len(failures), "failures": failures}

    @staticmethod
    def as_models(manifest: dict[str, Any]) -> tuple[GeneratedArtifact, ...]:
        return tuple(GeneratedArtifact(item["path"], item["size_bytes"], item["sha256"])
                     for item in manifest.get("artifacts", []))
