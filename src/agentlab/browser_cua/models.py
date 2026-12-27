"""Typed task, action and observation contracts for browser computer use."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
import hashlib
import json
import re

TASK_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,79}$")


@dataclass(frozen=True)
class BrowserAction:
    action_id: str
    action_type: str
    role: str
    accessible_name: str
    value: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.action_id, str) or not self.action_id or len(self.action_id) > 80:
            raise ValueError("action_id must be non-empty and bounded")
        if not isinstance(self.action_type, str) or self.action_type not in {"click", "fill", "press"}:
            raise ValueError("unsupported browser action type")
        if not isinstance(self.role, str) or not self.role or not isinstance(self.accessible_name, str) or not self.accessible_name or len(self.accessible_name) > 200:
            raise ValueError("action role and accessible name must be non-empty and bounded")
        if self.value is not None and (not isinstance(self.value, str) or len(self.value) > 500):
            raise ValueError("action value must be a string of at most 500 characters")

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        if self.value is not None:
            raw = self.value.encode("utf-8")
            payload["value"] = "[REDACTED]"
            payload["value_length"] = len(raw)
            payload["value_sha256"] = hashlib.sha256(raw).hexdigest()
        return payload


@dataclass(frozen=True)
class BrowserTask:
    task_id: str
    goal: str
    html_fixture: Path
    actions: tuple[BrowserAction, ...]
    success_text: str
    max_actions: int = 3
    max_steps: int = 8

    @classmethod
    def from_json(cls, path: str | Path, *, fixture_root: str | Path) -> "BrowserTask":
        source = Path(path)
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot load browser task JSON: {exc}") from exc
        required = {"task_id", "goal", "html_fixture", "actions", "success_text", "max_actions", "max_steps"}
        if not isinstance(data, dict) or set(data) != required:
            raise ValueError(f"browser task must contain exactly {sorted(required)}")
        if not isinstance(data["task_id"], str) or not TASK_ID.fullmatch(data["task_id"]):
            raise ValueError("task_id is invalid")
        for name, limit in (("goal", 400), ("html_fixture", 240), ("success_text", 200)):
            value = data[name]
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise ValueError(f"{name} must be a non-empty bounded string")
        for name in ("max_actions", "max_steps"):
            value = data[name]
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 20:
                raise ValueError(f"{name} must be an integer between 1 and 20")
        raw_actions = data["actions"]
        if not isinstance(raw_actions, list) or not raw_actions or len(raw_actions) > data["max_actions"]:
            raise ValueError("actions must be a non-empty list within max_actions")
        if len(raw_actions) > 20:
            raise ValueError("action plan exceeds the hard maximum of 20 actions")
        actions: list[BrowserAction] = []
        seen_ids: set[str] = set()
        for index, raw_action in enumerate(raw_actions):
            if not isinstance(raw_action, dict) or set(raw_action) - {"action_id", "action_type", "role", "accessible_name", "value"}:
                raise ValueError(f"action {index} has invalid structure")
            if not {"action_id", "action_type", "role", "accessible_name"}.issubset(raw_action):
                raise ValueError(f"action {index} is missing required fields")
            action = BrowserAction(
                raw_action["action_id"], raw_action["action_type"],
                raw_action["role"], raw_action["accessible_name"],
                raw_action.get("value"),
            )
            if action.action_id in seen_ids:
                raise ValueError("action IDs must be unique within a task")
            seen_ids.add(action.action_id)
            actions.append(action)
        minimum_steps = 2 * len(actions) + 2  # initial observe, action/observe pairs, postcondition
        if data["max_steps"] < minimum_steps:
            raise ValueError(f"max_steps must be at least {minimum_steps} for this action plan")
        root = Path(fixture_root).resolve()
        fixture = (root / data["html_fixture"]).resolve()
        try:
            fixture.relative_to(root)
        except ValueError as exc:
            raise ValueError("HTML fixture must remain inside the fixture root") from exc
        if not fixture.is_file() or fixture.suffix.lower() not in {".html", ".htm"}:
            raise ValueError("HTML fixture must be an existing .html file inside fixture root")
        if fixture.stat().st_size > 250_000:
            raise ValueError("HTML fixture exceeds 250 KB")
        return cls(data["task_id"], data["goal"].strip(), fixture, tuple(actions),
                   data["success_text"].strip(), data["max_actions"], data["max_steps"])


@dataclass(frozen=True)
class BrowserObservation:
    sequence: int
    url: str
    title: str
    visible_text: str
    interactive_elements: tuple[dict[str, str], ...]
    dom_sha256: str
    redactions_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
