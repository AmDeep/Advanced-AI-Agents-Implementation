"""SQLite event journal with per-workflow hash chains and idempotent step results."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator

from .contracts import canonical_json
from ..observability import json_safe


@dataclass(frozen=True)
class EventRecord:
    workflow_id: str
    sequence: int
    event_type: str
    timestamp: str
    payload: dict[str, Any]
    previous_hash: str
    event_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id, "sequence": self.sequence,
            "event_type": self.event_type, "timestamp": self.timestamp,
            "payload": self.payload, "previous_hash": self.previous_hash, "event_hash": self.event_hash,
        }


@contextmanager
def _connection(path: Path) -> Iterator[sqlite3.Connection]:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


class SQLiteEventJournal:
    """Append-only workflow event store. Hashes detect edits, not malicious rewrites of the DB."""

    GENESIS = "0" * 64

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        with _connection(self.path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS workflow_events (
                    workflow_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL,
                    PRIMARY KEY(workflow_id, sequence)
                );
                CREATE TABLE IF NOT EXISTS step_results (
                    idempotency_key TEXT PRIMARY KEY,
                    workflow_id TEXT NOT NULL,
                    step_name TEXT NOT NULL,
                    output_json TEXT NOT NULL,
                    output_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
            """)

    @staticmethod
    def _hash(workflow_id: str, sequence: int, event_type: str, timestamp: str,
              payload_json: str, previous_hash: str) -> str:
        body = "|".join((workflow_id, str(sequence), event_type, timestamp, payload_json, previous_hash))
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def append(self, workflow_id: str, event_type: str, payload: dict[str, Any]) -> EventRecord:
        if not isinstance(workflow_id, str) or not workflow_id.strip():
            raise ValueError("workflow_id must be non-empty")
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("event_type must be non-empty")
        if not isinstance(payload, dict):
            raise TypeError("event payload must be a dictionary")
        # Never persist common API-key/bearer-token patterns in telemetry events.
        safe_payload = json_safe(payload)
        payload_json = canonical_json(safe_payload)
        timestamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        with _connection(self.path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            prior = conn.execute(
                "SELECT sequence,event_hash FROM workflow_events WHERE workflow_id=? ORDER BY sequence DESC LIMIT 1",
                (workflow_id,),
            ).fetchone()
            sequence = int(prior["sequence"]) + 1 if prior else 1
            previous_hash = str(prior["event_hash"]) if prior else self.GENESIS
            event_hash = self._hash(workflow_id, sequence, event_type, timestamp, payload_json, previous_hash)
            conn.execute(
                "INSERT INTO workflow_events VALUES(?,?,?,?,?,?,?)",
                (workflow_id, sequence, event_type, timestamp, payload_json, previous_hash, event_hash),
            )
        return EventRecord(workflow_id, sequence, event_type, timestamp, safe_payload, previous_hash, event_hash)

    def events(self, workflow_id: str) -> list[EventRecord]:
        with _connection(self.path) as conn:
            rows = conn.execute(
                "SELECT * FROM workflow_events WHERE workflow_id=? ORDER BY sequence", (workflow_id,)
            ).fetchall()
        return [EventRecord(
            row["workflow_id"], row["sequence"], row["event_type"], row["timestamp"],
            json.loads(row["payload_json"]), row["previous_hash"], row["event_hash"],
        ) for row in rows]

    def verify(self, workflow_id: str) -> dict[str, Any]:
        rows = self.events(workflow_id)
        expected_previous = self.GENESIS
        issues: list[str] = []
        for expected_sequence, event in enumerate(rows, start=1):
            if event.sequence != expected_sequence:
                issues.append(f"sequence gap at {event.sequence}; expected {expected_sequence}")
            if event.previous_hash != expected_previous:
                issues.append(f"previous hash mismatch at sequence {event.sequence}")
            payload_json = canonical_json(event.payload)
            expected_hash = self._hash(
                event.workflow_id, event.sequence, event.event_type, event.timestamp,
                payload_json, event.previous_hash,
            )
            if event.event_hash != expected_hash:
                issues.append(f"event hash mismatch at sequence {event.sequence}")
            expected_previous = event.event_hash
        return {"workflow_id": workflow_id, "event_count": len(rows), "valid": not issues, "issues": issues,
                "head_hash": expected_previous}

    def get_step_result(self, idempotency_key: str) -> dict[str, Any] | None:
        with _connection(self.path) as conn:
            row = conn.execute("SELECT output_json,output_hash FROM step_results WHERE idempotency_key=?",
                               (idempotency_key,)).fetchone()
        if row is None:
            return None
        output = json.loads(row["output_json"])
        actual = hashlib.sha256(canonical_json(output).encode("utf-8")).hexdigest()
        if actual != row["output_hash"]:
            raise ValueError("stored idempotent step result failed its content hash")
        return output

    def save_step_result(self, idempotency_key: str, workflow_id: str, step_name: str,
                         output: dict[str, Any]) -> None:
        output_json = canonical_json(output)
        output_hash = hashlib.sha256(output_json.encode("utf-8")).hexdigest()
        created_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        with _connection(self.path) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO step_results VALUES(?,?,?,?,?,?)",
                (idempotency_key, workflow_id, step_name, output_json, output_hash, created_at),
            )
            row = conn.execute("SELECT output_hash FROM step_results WHERE idempotency_key=?",
                               (idempotency_key,)).fetchone()
            if row is None or row["output_hash"] != output_hash:
                raise ValueError("idempotency key already exists with a different result")
