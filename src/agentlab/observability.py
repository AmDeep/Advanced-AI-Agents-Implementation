"""Structured run events, secret redaction, and artifact integrity manifests."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from threading import RLock
from typing import Any
import uuid

_SECRET_PATTERNS = (
    re.compile(r"(?i)(gsk_[A-Za-z0-9]{16,})"),
    re.compile(r"(?i)(sk-[A-Za-z0-9_-]{16,})"),
    re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~-]{12,}"),
    re.compile(r"(?i)(api[_-]?key\s*[:=]\s*)[^\s,;]+"),
)


def redact_secrets(value: str) -> str:
    """Redact common API-key and bearer-token shapes before writing traces."""
    text = value
    text = _SECRET_PATTERNS[0].sub("[REDACTED_GROQ_KEY]", text)
    text = _SECRET_PATTERNS[1].sub("[REDACTED_API_KEY]", text)
    text = _SECRET_PATTERNS[2].sub(r"\1[REDACTED_TOKEN]", text)
    text = _SECRET_PATTERNS[3].sub(r"\1[REDACTED]", text)
    return text


def json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, str):
        return redact_secrets(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact_secrets(str(value))


def write_json_atomic(path: str | Path, payload: Any) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(json_safe(payload), indent=2, sort_keys=True, allow_nan=False) + "\n"
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
            temporary = Path(handle.name)
        os.replace(temporary, target)
        temporary = None
        return target
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


@dataclass(frozen=True)
class TraceEvent:
    sequence: int
    run_id: str
    event: str
    timestamp: str
    payload: dict[str, Any]


class RunRecorder:
    def __init__(self, path: str | Path, *, run_id: str | None = None) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id or uuid.uuid4().hex
        self._lock = RLock()
        self.sequence = self._read_last_sequence()

    def _read_last_sequence(self) -> int:
        if not self.path.exists():
            return 0
        last_sequence = 0
        with self.path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid JSONL trace at line {line_number}") from exc
                if record.get("run_id") == self.run_id:
                    sequence = record.get("sequence")
                    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence <= 0:
                        raise ValueError(f"invalid trace sequence at line {line_number}")
                    last_sequence = max(last_sequence, sequence)
        return last_sequence

    def record(self, event: str, **payload: Any) -> TraceEvent:
        if not isinstance(event, str) or not event.strip():
            raise ValueError("event name must be a non-empty string")
        with self._lock:
            next_sequence = self.sequence + 1
            item = TraceEvent(
                sequence=next_sequence,
                run_id=self.run_id,
                event=event,
                timestamp=datetime.now(timezone.utc).isoformat(),
                payload=json_safe(payload),
            )
            rendered = json.dumps(asdict(item), sort_keys=True, allow_nan=False) + "\n"
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(rendered)
                handle.flush()
            self.sequence = next_sequence
            return item


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_artifact_manifest(root: str | Path, files: list[str | Path], *, run_id: str) -> dict[str, Any]:
    base = Path(root).resolve()
    if not base.is_dir():
        raise NotADirectoryError(base)
    entries = []
    seen_paths: set[str] = set()
    for item in sorted((Path(f) for f in files), key=lambda p: str(p)):
        path = item if item.is_absolute() else base / item
        resolved = path.resolve()
        if base not in resolved.parents and resolved != base:
            raise ValueError(f"artifact escapes manifest root: {item}")
        if not resolved.is_file():
            raise FileNotFoundError(resolved)
        relative = str(resolved.relative_to(base))
        if relative in seen_paths:
            raise ValueError(f"duplicate artifact path: {relative}")
        seen_paths.add(relative)
        entries.append({
            "path": relative,
            "size_bytes": resolved.stat().st_size,
            "sha256": sha256_file(resolved),
        })
    return {"schema_version": "1.0", "run_id": run_id, "hash_algorithm": "sha256", "artifacts": entries}
