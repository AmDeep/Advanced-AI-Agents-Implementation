"""Mock computer-use agent with strict observation/action contracts.

This adapter is intentionally a mock desktop. It does not connect to a real
browser, desktop, account, or operating-system session.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MockDesktop:
    title: str = "Demo Browser"
    url: str = "https://example.test"
    text: str = "Welcome. Search field: agent systems. Button: Open report."
    clicks: int = 0
    typed: str = ""
    action_ids: set[str] = field(default_factory=set)

    def observe(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "visible_text": self.text,
            "clicks": self.clicks,
            "typed": self.typed,
        }

    def act(self, action: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(action, dict):
            return {"ok": False, "result": "action must be an object"}
        kind = action.get("type")
        action_id = action.get("action_id")
        if action_id is not None:
            if not isinstance(action_id, str) or not action_id.strip() or len(action_id) > 128:
                return {"ok": False, "result": "action_id must be a non-empty string of at most 128 characters"}
            if action_id in self.action_ids:
                return {"ok": False, "result": "duplicate action_id rejected"}
        allowed_shapes = {
            "click": {"type", "target", "action_id"},
            "type": {"type", "target", "text", "action_id"},
        }
        if kind not in allowed_shapes:
            return {"ok": False, "result": "unsupported action type"}
        if set(action) - allowed_shapes[kind]:
            return {"ok": False, "result": "unexpected action field rejected"}
        target = action.get("target")
        if not isinstance(target, str) or not target.strip():
            return {"ok": False, "result": "target must be a non-empty string"}
        if kind == "click" and target in {"Open report", "Search"}:
            self.clicks += 1
            if target == "Open report":
                self.title = "Report Preview"
                self.text = "Report ready. Status: complete."
            if action_id:
                self.action_ids.add(action_id)
            return {"ok": True, "result": f"clicked:{target}", "verified": True}
        if kind == "type" and target == "Search" and isinstance(action.get("text"), str):
            typed_text = action["text"]
            if len(typed_text) > 120:
                return {"ok": False, "result": "text exceeds 120-character policy"}
            if any(ord(char) < 32 and char not in "\t\n" for char in typed_text):
                return {"ok": False, "result": "control characters are not permitted"}
            self.typed = typed_text
            if action_id:
                self.action_ids.add(action_id)
            return {"ok": True, "result": "text entered", "verified": self.typed == typed_text}
        return {"ok": False, "result": "target rejected by allowlist"}


class CUAAgent:
    def __init__(self, desktop: MockDesktop, *, max_steps: int = 5, max_actions: int = 5) -> None:
        if max_steps < 1 or max_actions < 1:
            raise ValueError("step and action budgets must be positive")
        self.desktop = desktop
        self.max_steps = max_steps
        self.max_actions = max_actions
        self.trace: list[dict[str, Any]] = []

    def run_open_report(self) -> dict[str, Any]:
        actions_taken = 0
        for step in range(self.max_steps):
            observation = self.desktop.observe()
            self.trace.append({"phase": "observe", "step": step + 1, "data": observation})
            if "Status: complete" in observation["visible_text"]:
                return {
                    "success": True, "steps": len(self.trace), "actions": actions_taken,
                    "final_observation": observation, "trace": self.trace,
                }
            if actions_taken >= self.max_actions:
                break
            if "Open report" not in observation["visible_text"]:
                self.trace.append({"phase": "stop", "reason": "expected control not present in observation"})
                break
            planned = {"type": "click", "target": "Open report", "action_id": "open-report-once"}
            self.trace.append({"phase": "plan", "step": step + 1, "data": planned})
            result = self.desktop.act(planned)
            actions_taken += 1
            self.trace.append({"phase": "act", "step": step + 1, "data": result})
            if not result["ok"]:
                break
        final = self.desktop.observe()
        success = "Status: complete" in final["visible_text"]
        return {
            "success": success, "steps": len(self.trace), "actions": actions_taken,
            "final_observation": final, "trace": self.trace,
        }
