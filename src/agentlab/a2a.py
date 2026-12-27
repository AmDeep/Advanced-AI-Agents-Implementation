"""Local A2A study adapter: agent discovery and durable task lifecycle.

This module models selected A2A domain concepts for offline learning. It is not
an A2A protocol server/client and does not implement official wire schemas,
transports, authentication, streaming, push notifications, or conformance.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
import time
from typing import Any, Iterator


TASK_STATES = frozenset({
    "submitted", "working", "input-required", "auth-required",
    "completed", "failed", "canceled", "rejected",
})
TERMINAL_STATES = frozenset({"completed", "failed", "canceled", "rejected"})
_ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "submitted": frozenset({"working", "input-required", "auth-required", "failed", "canceled", "rejected"}),
    "working": frozenset({"working", "input-required", "auth-required", "completed", "failed", "canceled"}),
    "input-required": frozenset({"working", "failed", "canceled", "rejected"}),
    "auth-required": frozenset({"working", "failed", "canceled", "rejected"}),
    "completed": frozenset(),
    "failed": frozenset(),
    "canceled": frozenset(),
    "rejected": frozenset(),
}


def _required(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _json(value: Any, label: str) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be JSON-serializable without NaN or Infinity") from exc


@dataclass(frozen=True)
class AgentDescriptor:
    """A local capability descriptor inspired by (but not equal to) AgentCard."""

    agent_id: str
    name: str
    description: str
    endpoint: str
    capabilities: tuple[str, ...]
    protocol_version: str = "study-local-1"
    input_modes: tuple[str, ...] = ("text/plain", "application/json")
    output_modes: tuple[str, ...] = ("text/plain", "application/json")
    auth_schemes: tuple[str, ...] = ()
    metadata: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        for field_name in ("agent_id", "name", "description", "endpoint", "protocol_version"):
            _required(getattr(self, field_name), field_name)
        for field_name in ("capabilities", "input_modes", "output_modes", "auth_schemes"):
            values = getattr(self, field_name)
            if not isinstance(values, (tuple, list)):
                raise TypeError(f"{field_name} must be a sequence of strings")
            if field_name != "auth_schemes" and not values:
                raise ValueError(f"{field_name} must not be empty")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{field_name} must contain only non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{field_name} values must be unique")
        if not isinstance(self.metadata or {}, dict):
            raise TypeError("metadata must be an object")
        _json(self.metadata or {}, "metadata")

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "endpoint": self.endpoint,
            "protocol_version": self.protocol_version,
            "capabilities": list(self.capabilities),
            "input_modes": list(self.input_modes),
            "output_modes": list(self.output_modes),
            "auth_schemes": list(self.auth_schemes),
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "AgentDescriptor":
        if not isinstance(value, dict):
            raise TypeError("agent descriptor must be an object")
        allowed = {
            "agent_id", "name", "description", "endpoint", "protocol_version",
            "capabilities", "input_modes", "output_modes", "auth_schemes", "metadata",
        }
        unknown = set(value) - allowed
        if unknown:
            raise ValueError(f"unknown agent descriptor fields: {sorted(unknown)}")
        return cls(
            agent_id=value.get("agent_id", ""), name=value.get("name", ""),
            description=value.get("description", ""), endpoint=value.get("endpoint", ""),
            protocol_version=value.get("protocol_version", "study-local-1"),
            capabilities=tuple(value.get("capabilities", ())),
            input_modes=tuple(value.get("input_modes", ("text/plain", "application/json"))),
            output_modes=tuple(value.get("output_modes", ("text/plain", "application/json"))),
            auth_schemes=tuple(value.get("auth_schemes", ())), metadata=value.get("metadata") or {},
        )


@dataclass(frozen=True)
class LocalTask:
    task_id: str
    context_id: str
    state: str
    input_message: dict[str, Any]
    status_message: str | None
    artifacts: tuple[dict[str, Any], ...]
    history: tuple[dict[str, Any], ...]
    metadata: dict[str, Any]
    revision: int
    created_at: float
    updated_at: float


class LocalA2AStore:
    """SQLite-backed local discovery/task store with guarded lifecycle changes.

    The data model is intentionally a local teaching profile. It demonstrates
    durable task/context/artifact semantics but does not make the store A2A
    wire-compatible. The separate message bus provides at-least-once delivery.
    """

    def __init__(self, path: str | Path, *, busy_timeout_seconds: float = 10.0) -> None:
        self.path = str(path)
        self.busy_timeout_seconds = max(0.1, float(busy_timeout_seconds))
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(
            self.path, timeout=self.busy_timeout_seconds, isolation_level="DEFERRED",
        )
        connection.row_factory = sqlite3.Row
        connection.execute(f"PRAGMA busy_timeout={int(self.busy_timeout_seconds * 1000)}")
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS local_agents (
                agent_id TEXT PRIMARY KEY,
                descriptor_json TEXT NOT NULL,
                updated_at REAL NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS local_tasks (
                task_id TEXT PRIMARY KEY,
                context_id TEXT NOT NULL,
                state TEXT NOT NULL,
                input_message_json TEXT NOT NULL,
                status_message TEXT,
                artifacts_json TEXT NOT NULL,
                history_json TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                revision INTEGER NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_local_tasks_context ON local_tasks(context_id, created_at)")

    def register_agent(self, descriptor: AgentDescriptor) -> None:
        if not isinstance(descriptor, AgentDescriptor):
            raise TypeError("descriptor must be an AgentDescriptor")
        payload = _json(descriptor.to_dict(), "agent descriptor")
        now = time.time()
        with self._connect() as db:
            db.execute(
                "INSERT INTO local_agents(agent_id, descriptor_json, updated_at) VALUES(?,?,?) "
                "ON CONFLICT(agent_id) DO UPDATE SET descriptor_json=excluded.descriptor_json, updated_at=excluded.updated_at",
                (descriptor.agent_id, payload, now),
            )

    def discover(self, capability: str) -> list[AgentDescriptor]:
        capability = _required(capability, "capability")
        with self._connect() as db:
            rows = db.execute("SELECT descriptor_json FROM local_agents ORDER BY agent_id").fetchall()
        descriptors = [AgentDescriptor.from_dict(json.loads(row["descriptor_json"])) for row in rows]
        return [item for item in descriptors if capability in item.capabilities]

    def create_task(
        self,
        task_id: str,
        context_id: str,
        input_message: dict[str, Any],
        *,
        metadata: dict[str, Any] | None = None,
    ) -> LocalTask:
        task_id = _required(task_id, "task_id")
        context_id = _required(context_id, "context_id")
        if not isinstance(input_message, dict):
            raise TypeError("input_message must be an object")
        now = time.time()
        first_event = {"state": "submitted", "message": "Task accepted locally", "timestamp": now}
        with self._connect() as db:
            try:
                db.execute(
                    "INSERT INTO local_tasks(task_id, context_id, state, input_message_json, status_message, "
                    "artifacts_json, history_json, metadata_json, revision, created_at, updated_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (task_id, context_id, "submitted", _json(input_message, "input_message"),
                     first_event["message"], "[]", _json([first_event], "history"),
                     _json(metadata or {}, "metadata"), 0, now, now),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError(f"task_id already exists: {task_id}") from exc
        task = self.get_task(task_id)
        assert task is not None
        return task

    @staticmethod
    def _to_task(row: sqlite3.Row) -> LocalTask:
        return LocalTask(
            task_id=row["task_id"], context_id=row["context_id"], state=row["state"],
            input_message=json.loads(row["input_message_json"]), status_message=row["status_message"],
            artifacts=tuple(json.loads(row["artifacts_json"])), history=tuple(json.loads(row["history_json"])),
            metadata=json.loads(row["metadata_json"]), revision=int(row["revision"]),
            created_at=float(row["created_at"]), updated_at=float(row["updated_at"]),
        )

    def get_task(self, task_id: str) -> LocalTask | None:
        task_id = _required(task_id, "task_id")
        with self._connect() as db:
            row = db.execute("SELECT * FROM local_tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._to_task(row) if row else None

    def list_context_tasks(self, context_id: str) -> list[LocalTask]:
        context_id = _required(context_id, "context_id")
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM local_tasks WHERE context_id=? ORDER BY created_at, task_id", (context_id,),
            ).fetchall()
        return [self._to_task(row) for row in rows]

    def transition_task(
        self,
        task_id: str,
        new_state: str,
        *,
        message: str | None = None,
        expected_revision: int | None = None,
    ) -> LocalTask:
        task_id = _required(task_id, "task_id")
        new_state = _required(new_state, "new_state")
        if new_state not in TASK_STATES:
            raise ValueError(f"unsupported task state: {new_state}")
        if message is not None and not isinstance(message, str):
            raise TypeError("message must be a string or None")
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM local_tasks WHERE task_id=?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(task_id)
            current = row["state"]
            revision = int(row["revision"])
            if expected_revision is not None and revision != expected_revision:
                raise RuntimeError(f"stale task revision: expected {expected_revision}, found {revision}")
            if new_state != current and new_state not in _ALLOWED_TRANSITIONS[current]:
                raise ValueError(f"invalid task transition: {current} -> {new_state}")
            if new_state == current:
                db.commit()
                return self._to_task(row)
            history = json.loads(row["history_json"])
            event = {"state": new_state, "message": message or "", "timestamp": now}
            history.append(event)
            db.execute(
                "UPDATE local_tasks SET state=?, status_message=?, history_json=?, revision=?, updated_at=? "
                "WHERE task_id=? AND revision=?",
                (new_state, message, _json(history, "history"), revision + 1, now, task_id, revision),
            )
            updated = db.execute("SELECT * FROM local_tasks WHERE task_id=?", (task_id,)).fetchone()
            db.commit()
        assert updated is not None
        return self._to_task(updated)

    def add_artifact(
        self,
        task_id: str,
        artifact_id: str,
        name: str,
        media_type: str,
        content: dict[str, Any],
    ) -> LocalTask:
        task_id = _required(task_id, "task_id")
        artifact = {
            "artifact_id": _required(artifact_id, "artifact_id"),
            "name": _required(name, "name"),
            "media_type": _required(media_type, "media_type"),
            "content": content,
            "created_at": time.time(),
        }
        _json(artifact, "artifact")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT state, artifacts_json FROM local_tasks WHERE task_id=?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(task_id)
            if row["state"] != "working":
                raise ValueError("artifacts may only be attached while a task is working")
            artifacts = json.loads(row["artifacts_json"])
            if any(item["artifact_id"] == artifact["artifact_id"] for item in artifacts):
                existing = next(item for item in artifacts if item["artifact_id"] == artifact["artifact_id"])
                if {k: v for k, v in existing.items() if k != "created_at"} != {k: v for k, v in artifact.items() if k != "created_at"}:
                    raise ValueError("artifact_id was reused with different content")
                db.commit()
                task = self.get_task(task_id)
                assert task is not None
                return task
            artifacts.append(artifact)
            db.execute(
                "UPDATE local_tasks SET artifacts_json=?, revision=revision+1, updated_at=? WHERE task_id=?",
                (_json(artifacts, "artifacts"), time.time(), task_id),
            )
            db.commit()
        task = self.get_task(task_id)
        assert task is not None
        return task
