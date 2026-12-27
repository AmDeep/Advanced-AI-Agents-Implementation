"""Authenticated FastAPI control plane for offline reference project runs.

This is a local/single-process control surface, not a distributed job scheduler.
Use a durable queue and external identity provider before exposing it to untrusted
networks or operating long-running production agents.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hmac
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
import uuid
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..topic_projects.runner import PROJECTS, run_project


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_slug: str
    timeout_seconds: float = Field(default=180.0, ge=1.0, le=600.0)

    @field_validator("project_slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if value not in PROJECTS:
            raise ValueError(f"unknown project slug: {value}")
        return value


class RateLimiter:
    def __init__(self, *, requests: int = 10, window_seconds: float = 60.0,
                 clock=time.monotonic) -> None:
        if isinstance(requests, bool) or not isinstance(requests, int) or requests < 1:
            raise ValueError("requests must be a positive integer")
        if (isinstance(window_seconds, bool) or not isinstance(window_seconds, (int, float))
                or window_seconds <= 0):
            raise ValueError("window_seconds must be positive")
        self.requests, self.window_seconds, self.clock = requests, float(window_seconds), clock
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, identity: str) -> bool:
        now = self.clock()
        with self._lock:
            hits = [value for value in self._hits.get(identity, []) if now - value < self.window_seconds]
            if len(hits) >= self.requests:
                self._hits[identity] = hits
                return False
            hits.append(now)
            self._hits[identity] = hits
            return True


class RunIndex:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY, project_slug TEXT NOT NULL, status TEXT NOT NULL,
                output_dir TEXT NOT NULL, created_at TEXT NOT NULL, summary_json TEXT
            )""")

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=15.0)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA journal_mode=WAL")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def put(self, run_id: str, slug: str, status: str, output_dir: str, summary: dict[str, Any] | None) -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO runs VALUES(?,?,?,?,?,?) ON CONFLICT(run_id) DO UPDATE SET "
                "project_slug=excluded.project_slug,status=excluded.status,output_dir=excluded.output_dir,"
                "summary_json=excluded.summary_json",
                (run_id, slug, status, output_dir, datetime.now(timezone.utc).isoformat(),
                 json.dumps(summary, sort_keys=True, allow_nan=False) if summary else None),
            )

    def list(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError("limit must be 1..100 and offset must be non-negative")
        with self._connect() as db:
            rows = db.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["summary"] = json.loads(item.pop("summary_json")) if item.get("summary_json") else None
            results.append(item)
        return results

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["summary"] = json.loads(result.pop("summary_json")) if result.get("summary_json") else None
        return result


class BearerAuth:
    def __init__(self, token: str) -> None:
        if not isinstance(token, str) or len(token) < 24:
            raise ValueError("control-plane bearer token must contain at least 24 characters")
        self.token = token

    def verify(self, authorization: str | None) -> bool:
        if not authorization or not authorization.startswith("Bearer "):
            return False
        supplied = authorization[7:]
        return hmac.compare_digest(supplied, self.token)


def create_app(*, data_dir: str | Path, api_token: str | None = None,
               rate_limit_requests: int = 10) -> FastAPI:
    token = api_token or os.getenv("AGENTLAB_CONTROL_TOKEN")
    auth = BearerAuth(token or "")
    root = Path(data_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    index = RunIndex(root / "control_plane.sqlite3")
    limiter = RateLimiter(requests=rate_limit_requests)
    app = FastAPI(title="Agent Systems Lab Control Plane", version="0.8.0",
                  description="Single-process authenticated runner for offline agent workflow projects.")
    app.state.data_dir = root
    app.state.run_index = index

    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": "single-process-reference-control-plane"}

    def authorize(authorization: str | None = Header(default=None)) -> str:
        if not auth.verify(authorization):
            raise HTTPException(status_code=401, detail="unauthorized")
        identity = "token:" + hashlib_token(authorization or "")
        if not limiter.allow(identity):
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        return identity

    @app.get("/v1/projects")
    def list_projects(_identity: str = Depends(authorize)) -> dict[str, Any]:
        return {"count": len(PROJECTS), "projects": list(PROJECTS)}

    @app.get("/v1/runs")
    def list_runs(limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0),
                  _identity: str = Depends(authorize)) -> dict[str, Any]:
        rows = index.list(limit=limit, offset=offset)
        return {"count": len(rows), "limit": limit, "offset": offset, "runs": rows}

    @app.post("/v1/runs", status_code=201)
    def create_run(payload: RunRequest, _identity: str = Depends(authorize)) -> dict[str, Any]:
        if payload.project_slug not in PROJECTS:
            raise HTTPException(status_code=422, detail="unknown project slug")
        run_id = uuid.uuid4().hex
        target = root / "runs" / run_id
        index.put(run_id, payload.project_slug, "running", str(target), None)
        try:
            result = run_project(payload.project_slug, output_dir=target,
                                 timeout_seconds=payload.timeout_seconds, run_id=run_id)
            if result["run_id"] != run_id:
                raise RuntimeError("control-plane run ID diverged from workflow run ID")
            summary_path = target / "run_summary.json"
            summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else result
            index.put(run_id, payload.project_slug, result["status"], str(target), summary)
            return {"run_id": run_id, "status": result["status"], "project_slug": payload.project_slug,
                    "summary_url": f"/v1/runs/{run_id}", "events_url": f"/v1/runs/{run_id}/events",
                    "artifact_count": sum(item.is_file() for item in target.rglob("*"))}
        except Exception as exc:
            index.put(run_id, payload.project_slug, "error", str(target), {"error": f"{type(exc).__name__}: {exc}"})
            raise HTTPException(status_code=500, detail="project run failed; inspect the local control-plane logs") from exc

    @app.get("/v1/runs/{run_id}")
    def get_run(run_id: str, _identity: str = Depends(authorize)) -> dict[str, Any]:
        row = index.get(run_id)
        if row is None:
            raise HTTPException(status_code=404, detail="run not found")
        return row

    @app.get("/v1/runs/{run_id}/events")
    def get_events(run_id: str, _identity: str = Depends(authorize)) -> dict[str, Any]:
        row = index.get(run_id)
        if row is None:
            raise HTTPException(status_code=404, detail="run not found")
        path = Path(row["output_dir"]) / "events.jsonl"
        if not path.is_file():
            return {"run_id": run_id, "events": []}
        events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return {"run_id": run_id, "count": len(events), "events": events}

    return app


def hashlib_token(value: str) -> str:
    import hashlib
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
