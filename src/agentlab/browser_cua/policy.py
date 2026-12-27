"""Strict JSON-configurable allowlist and budget policy for browser actions."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from .models import BrowserAction


class BrowserPolicyError(PermissionError):
    """Raised when an action is outside the configured browser policy."""


@dataclass(frozen=True)
class BrowserActionPolicy:
    allowed_action_types: frozenset[str] = frozenset({"click", "fill"})
    allowed_button_names: frozenset[str] = frozenset({"Open report"})
    allowed_input_names: frozenset[str] = frozenset({"Report name"})
    allowed_keys: frozenset[str] = frozenset({"Enter", "Escape", "Tab"})
    max_action_count: int = 4
    max_visible_text_chars: int = 12_000
    max_dom_nodes_reported: int = 80
    block_all_network_requests: bool = True
    unique_locator_required: bool = True

    def __post_init__(self) -> None:
        supported = {"click", "fill", "press"}
        if not isinstance(self.allowed_action_types, frozenset) or not self.allowed_action_types or self.allowed_action_types - supported:
            raise ValueError("browser action type policy contains unsupported or no actions")
        for field_name in ("allowed_button_names", "allowed_input_names", "allowed_keys"):
            values = getattr(self, field_name)
            if not isinstance(values, frozenset) or any(not isinstance(item, str) or not item or len(item) > 200 for item in values):
                raise ValueError(f"{field_name} must be a frozenset of bounded non-empty strings")
        for field_name, minimum, maximum in (("max_action_count", 1, 20),
                                               ("max_visible_text_chars", 100, 100_000),
                                               ("max_dom_nodes_reported", 1, 500)):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
                raise ValueError(f"{field_name} must be an integer between {minimum} and {maximum}")
        for field_name in ("block_all_network_requests", "unique_locator_required"):
            if not isinstance(getattr(self, field_name), bool):
                raise ValueError(f"{field_name} must be boolean")

    @classmethod
    def from_json(cls, path: str | Path) -> "BrowserActionPolicy":
        source = Path(path)
        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot load browser policy: {exc}") from exc
        fields = {"allowed_action_types", "allowed_button_names", "allowed_input_names", "allowed_keys",
                  "max_action_count", "max_visible_text_chars", "max_dom_nodes_reported",
                  "block_all_network_requests", "unique_locator_required"}
        if not isinstance(payload, dict) or set(payload) != fields:
            raise ValueError(f"browser policy must contain exactly {sorted(fields)}")
        list_fields = {"allowed_action_types", "allowed_button_names", "allowed_input_names", "allowed_keys"}
        values: dict[str, Any] = {}
        for name in list_fields:
            raw = payload[name]
            if not isinstance(raw, list) or any(not isinstance(item, str) or not item for item in raw):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(raw) != len(set(raw)):
                raise ValueError(f"{name} must contain unique values")
            values[name] = frozenset(raw)
        for name in fields - list_fields:
            values[name] = payload[name]
        # Browser tasks in this reference portfolio must keep network denied.
        if payload["block_all_network_requests"] is not True:
            raise ValueError("reference browser policy must keep network requests disabled")
        return cls(**values)

    def validate(self, action: BrowserAction, *, used_actions: int) -> None:
        if action.action_type not in self.allowed_action_types:
            raise BrowserPolicyError(f"action type is not allowed: {action.action_type}")
        if used_actions >= self.max_action_count:
            raise BrowserPolicyError("browser action budget exhausted")
        if action.role == "button" and action.action_type == "click":
            if action.accessible_name not in self.allowed_button_names:
                raise BrowserPolicyError(f"button is not allowlisted: {action.accessible_name}")
        elif action.role in {"textbox", "combobox"} and action.action_type == "fill":
            if action.accessible_name not in self.allowed_input_names:
                raise BrowserPolicyError(f"input is not allowlisted: {action.accessible_name}")
            if action.value is None or len(action.value) > 500:
                raise BrowserPolicyError("fill requires a bounded value")
        elif action.action_type == "press":
            if action.role not in {"textbox", "button"}:
                raise BrowserPolicyError("press is only allowed on textboxes and buttons")
            if action.value not in self.allowed_keys:
                raise BrowserPolicyError(f"key is not allowlisted: {action.value}")
        else:
            raise BrowserPolicyError("action role/type combination is not allowed")
