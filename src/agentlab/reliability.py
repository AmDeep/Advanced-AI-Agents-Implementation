"""Retry budgets, circuit breaking, idempotency, and checkpoints for long tasks."""
from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable, TypeVar

T = TypeVar("T")


class CircuitOpen(RuntimeError):
    pass


@dataclass
class CircuitBreaker:
    failure_threshold: int = 3
    reset_after_seconds: float = 10.0
    failures: int = 0
    opened_at: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.failure_threshold, int) or isinstance(self.failure_threshold, bool) or self.failure_threshold < 1:
            raise ValueError("failure_threshold must be a positive integer")
        if not isinstance(self.reset_after_seconds, (int, float)) or isinstance(self.reset_after_seconds, bool) or not math.isfinite(self.reset_after_seconds) or self.reset_after_seconds < 0:
            raise ValueError("reset_after_seconds must be finite and non-negative")

    @property
    def is_open(self) -> bool:
        if self.opened_at is None:
            return False
        if time.monotonic() - self.opened_at >= self.reset_after_seconds:
            self.opened_at = None
            self.failures = 0
            return False
        return True

    def call(self, function: Callable[[], T]) -> T:
        if self.is_open:
            raise CircuitOpen("circuit breaker is open")
        try:
            result = function()
            self.failures = 0
            return result
        except Exception:
            self.failures += 1
            if self.failures >= self.failure_threshold:
                self.opened_at = time.monotonic()
            raise


def retry(operation: Callable[[], T], *, attempts: int = 3, retry_on: tuple[type[Exception], ...] = (Exception,), delay_seconds: float = 0.0) -> T:
    if not callable(operation):
        raise TypeError("operation must be callable")
    if not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < 1:
        raise ValueError("attempts must be a positive integer")
    if not isinstance(retry_on, tuple) or not retry_on or any(
        not isinstance(item, type) or not issubclass(item, Exception) for item in retry_on
    ):
        raise ValueError("retry_on must be a non-empty tuple of Exception classes")
    if not isinstance(delay_seconds, (int, float)) or isinstance(delay_seconds, bool) or not math.isfinite(delay_seconds) or delay_seconds < 0:
        raise ValueError("delay_seconds must be finite and non-negative")
    last_error: Exception | None = None
    for index in range(attempts):
        try:
            return operation()
        except retry_on as exc:
            last_error = exc
            if index + 1 < attempts and delay_seconds:
                time.sleep(delay_seconds)
    assert last_error is not None
    raise last_error


class IdempotencyLedger:
    def __init__(self) -> None:
        self._results: dict[str, object] = {}

    def run_once(self, key: str, operation: Callable[[], T]) -> T:
        if key in self._results:
            return self._results[key]  # type: ignore[return-value]
        result = operation()
        self._results[key] = result
        return result


@dataclass
class Checkpoint:
    completed_steps: list[str]
    state: dict[str, object]

    def mark(self, step: str, **state_updates: object) -> None:
        if step not in self.completed_steps:
            self.completed_steps.append(step)
        self.state.update(state_updates)

    def should_run(self, step: str) -> bool:
        return step not in self.completed_steps

# Durable variants for multi-process/restart demonstrations. These are still
# single-host SQLite patterns; distributed side effects need transactional outbox
# or an external service that accepts idempotency keys.

import json
import math
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from typing import Any, Iterator


@contextmanager
def _sqlite_connection(path: str, *, timeout: float = 10.0, isolation_level: str | None = "DEFERRED") -> Iterator[sqlite3.Connection]:
    """Commit/rollback and always close a SQLite connection.

    sqlite3.Connection as a context manager manages transactions but does not
    close the connection; this helper makes resource ownership explicit.
    """
    db = sqlite3.connect(path, timeout=timeout, isolation_level=isolation_level)
    try:
        yield db
        if db.in_transaction:
            db.commit()
    except Exception:
        if db.in_transaction:
            db.rollback()
        raise
    finally:
        db.close()


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 0.0
    max_delay_seconds: float = 5.0
    multiplier: float = 2.0
    retry_on: tuple[type[Exception], ...] = (OSError, TimeoutError)

    def __post_init__(self) -> None:
        if not isinstance(self.max_attempts, int) or isinstance(self.max_attempts, bool) or self.max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        numeric_values = (self.base_delay_seconds, self.max_delay_seconds, self.multiplier)
        if any(not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) for value in numeric_values):
            raise ValueError("retry timing values must be finite numbers")
        if self.base_delay_seconds < 0 or self.max_delay_seconds < 0 or self.multiplier < 1:
            raise ValueError("invalid retry policy")
        if not isinstance(self.retry_on, tuple) or not self.retry_on or any(
            not isinstance(item, type) or not issubclass(item, Exception) for item in self.retry_on
        ):
            raise ValueError("retry_on must be a non-empty tuple of Exception classes")


def retry_with_policy(operation: Callable[[], T], policy: RetryPolicy) -> T:
    if not callable(operation):
        raise TypeError("operation must be callable")
    if not isinstance(policy, RetryPolicy):
        raise TypeError("policy must be a RetryPolicy")
    last_error: Exception | None = None
    delay = policy.base_delay_seconds
    for attempt in range(policy.max_attempts):
        try:
            return operation()
        except policy.retry_on as exc:
            last_error = exc
            if attempt + 1 < policy.max_attempts and delay:
                time.sleep(min(delay, policy.max_delay_seconds))
                delay = min(delay * policy.multiplier, policy.max_delay_seconds)
    if last_error is not None:
        raise last_error
    raise RuntimeError("retry operation did not run")


class SQLiteCheckpointStore:
    """Durable named checkpoints with JSON-serializable state."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with _sqlite_connection(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS checkpoints (
                workflow_id TEXT NOT NULL, step_id TEXT NOT NULL,
                state_json TEXT NOT NULL, updated_at REAL NOT NULL,
                PRIMARY KEY(workflow_id, step_id)
            )""")

    def mark(self, workflow_id: str, step_id: str, state: dict[str, Any] | None = None) -> None:
        if not workflow_id.strip() or not step_id.strip():
            raise ValueError("workflow_id and step_id must be non-empty")
        state_json = json.dumps(state or {}, sort_keys=True, allow_nan=False)
        with _sqlite_connection(self.path) as db:
            db.execute(
                "INSERT INTO checkpoints(workflow_id, step_id, state_json, updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(workflow_id, step_id) DO UPDATE SET state_json=excluded.state_json, updated_at=excluded.updated_at",
                (workflow_id, step_id, state_json, time.time()),
            )

    def completed(self, workflow_id: str, step_id: str) -> bool:
        with _sqlite_connection(self.path) as db:
            row = db.execute(
                "SELECT 1 FROM checkpoints WHERE workflow_id=? AND step_id=?",
                (workflow_id, step_id),
            ).fetchone()
        return row is not None

    def load(self, workflow_id: str, step_id: str) -> dict[str, Any] | None:
        with _sqlite_connection(self.path) as db:
            row = db.execute(
                "SELECT state_json FROM checkpoints WHERE workflow_id=? AND step_id=?",
                (workflow_id, step_id),
            ).fetchone()
        return json.loads(row[0]) if row else None


class SQLiteIdempotencyLedger:
    """Persist JSON-compatible results by key and reject concurrent in-progress keys.

    There is an unavoidable crash window between a side effect and committing its
    result. For exactly-once external effects, the destination system must accept
    an idempotency key or participate in a transaction/outbox protocol.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        with _sqlite_connection(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS idempotency (
                key TEXT PRIMARY KEY, status TEXT NOT NULL,
                result_json TEXT, error TEXT, updated_at REAL NOT NULL
            )""")

    def run_once(self, key: str, operation: Callable[[], T]) -> T:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("idempotency key must be non-empty")
        with self._lock, _sqlite_connection(self.path, timeout=10, isolation_level=None) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status, result_json, error FROM idempotency WHERE key=?", (key,)).fetchone()
            if row and row[0] == "completed":
                db.commit()
                return json.loads(row[1])
            if row and row[0] == "running":
                db.rollback()
                raise RuntimeError(f"idempotency key is already running: {key}")
            db.execute(
                "INSERT INTO idempotency(key, status, updated_at) VALUES(?, 'running', ?) "
                "ON CONFLICT(key) DO UPDATE SET status='running', error=NULL, updated_at=excluded.updated_at",
                (key, time.time()),
            )
            db.commit()
        try:
            result = operation()
            result_json = json.dumps(result, allow_nan=False)
        except Exception as exc:
            with _sqlite_connection(self.path) as db:
                db.execute(
                    "UPDATE idempotency SET status='failed', error=?, updated_at=? WHERE key=?",
                    (f"{type(exc).__name__}: {exc}"[:1000], time.time(), key),
                )
            raise
        with _sqlite_connection(self.path) as db:
            db.execute(
                "UPDATE idempotency SET status='completed', result_json=?, error=NULL, updated_at=? WHERE key=?",
                (result_json, time.time(), key),
            )
        return result  # type: ignore[return-value]

    def inspect(self, key: str) -> dict[str, Any] | None:
        """Return the operator-facing state for a single idempotency key."""
        if not isinstance(key, str) or not key.strip():
            raise ValueError("idempotency key must be non-empty")
        with _sqlite_connection(self.path) as db:
            row = db.execute(
                "SELECT status, result_json, error, updated_at FROM idempotency WHERE key=?",
                (key,),
            ).fetchone()
        if row is None:
            return None
        return {
            "key": key, "status": row[0],
            "result": json.loads(row[1]) if row[1] is not None else None,
            "error": row[2], "updated_at": row[3],
        }

    def recover_stale(
        self,
        key: str,
        *,
        older_than_seconds: float,
        operator_confirmed: bool = False,
    ) -> bool:
        """Mark an abandoned running key failed after explicit operator review.

        Recovery does not prove that the external side effect did not happen. The
        operator must reconcile the destination system before allowing a retry.
        """
        if not isinstance(key, str) or not key.strip():
            raise ValueError("idempotency key must be non-empty")
        if not isinstance(older_than_seconds, (int, float)) or isinstance(older_than_seconds, bool) or not math.isfinite(older_than_seconds) or older_than_seconds <= 0:
            raise ValueError("older_than_seconds must be finite and positive")
        if operator_confirmed is not True:
            raise PermissionError("operator confirmation is required to recover a stale key")
        cutoff = time.time() - older_than_seconds
        with _sqlite_connection(self.path, timeout=10, isolation_level=None) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status, updated_at FROM idempotency WHERE key=?", (key,)
            ).fetchone()
            if row is None or row[0] != "running" or row[1] > cutoff:
                db.rollback()
                return False
            db.execute(
                "UPDATE idempotency SET status='failed', error=?, updated_at=? WHERE key=? AND status='running'",
                (
                    "operator recovered stale running record; reconcile external side effects before retry",
                    time.time(), key,
                ),
            )
            db.commit()
            return db.total_changes > 0

