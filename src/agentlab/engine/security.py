"""Action-bound approvals and fail-closed tool broker for side-effecting tools."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import hmac
import json
import math
import secrets
import threading
import time
from typing import Any, Callable


class ActionRisk(str, Enum):
    READ = "read"
    WRITE = "write"
    DESTRUCTIVE = "destructive"


@dataclass(frozen=True)
class ActionPolicy:
    allowed_tools: frozenset[str]
    denied_tools: frozenset[str] = frozenset()
    approval_required_risks: frozenset[ActionRisk] = frozenset({ActionRisk.DESTRUCTIVE})
    allowed_roles: frozenset[str] = frozenset({"agent", "operator", "admin"})

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_tools, frozenset) or any(not isinstance(name, str) or not name for name in self.allowed_tools):
            raise TypeError("allowed_tools must be a frozenset of non-empty names")
        if not isinstance(self.denied_tools, frozenset) or any(not isinstance(name, str) or not name for name in self.denied_tools):
            raise TypeError("denied_tools must be a frozenset of non-empty names")
        if not isinstance(self.approval_required_risks, frozenset) or any(not isinstance(risk, ActionRisk) for risk in self.approval_required_risks):
            raise TypeError("approval_required_risks must contain ActionRisk values")
        if not isinstance(self.allowed_roles, frozenset) or not self.allowed_roles or any(not isinstance(role, str) or not role for role in self.allowed_roles):
            raise TypeError("allowed_roles must be a non-empty frozenset of role names")


@dataclass(frozen=True)
class ActionApproval:
    approval_id: str
    tool: str
    arguments_hash: str
    subject: str
    issued_at: float
    expires_at: float
    signature: str


class ActionApprovalAuthority:
    def __init__(self, secret: bytes, *, clock: Callable[[], float] = time.time) -> None:
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError("secret must be at least 32 bytes")
        self._secret, self._clock = secret, clock

    @staticmethod
    def _canonical(value: dict[str, Any]) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

    def issue(self, tool: str, arguments: dict[str, Any], *, subject: str, ttl_seconds: float = 180) -> ActionApproval:
        if not tool or not subject:
            raise ValueError("tool and subject are required")
        if isinstance(ttl_seconds, bool) or not math.isfinite(ttl_seconds) or ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be finite and positive")
        now = float(self._clock())
        args_hash = hashlib.sha256(self._canonical(arguments).encode()).hexdigest()
        approval_id = secrets.token_urlsafe(18)
        body = {"approval_id": approval_id, "tool": tool, "arguments_hash": args_hash,
                "subject": subject, "issued_at": now, "expires_at": now + ttl_seconds}
        signature = hmac.new(self._secret, self._canonical(body).encode(), hashlib.sha256).hexdigest()
        return ActionApproval(approval_id, tool, args_hash, subject, now, now + ttl_seconds, signature)

    def verify(self, approval: ActionApproval | None, tool: str, arguments: dict[str, Any]) -> bool:
        if not isinstance(approval, ActionApproval) or not isinstance(arguments, dict):
            return False
        try:
            now = float(self._clock())
            args_hash = hashlib.sha256(self._canonical(arguments).encode()).hexdigest()
            body = {"approval_id": approval.approval_id, "tool": approval.tool,
                    "arguments_hash": approval.arguments_hash, "subject": approval.subject,
                    "issued_at": approval.issued_at, "expires_at": approval.expires_at}
            expected = hmac.new(self._secret, self._canonical(body).encode(), hashlib.sha256).hexdigest()
            return (
                approval.tool == tool and approval.arguments_hash == args_hash
                and approval.issued_at <= now <= approval.expires_at
                and hmac.compare_digest(expected, approval.signature)
            )
        except (TypeError, ValueError, OverflowError):
            return False


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    risk: ActionRisk
    required: tuple[str, ...]
    argument_types: dict[str, type]
    handler: Callable[..., Any]

    def __post_init__(self) -> None:
        import re
        if not isinstance(self.name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", self.name):
            raise ValueError("tool name must be a lowercase identifier")
        if not isinstance(self.risk, ActionRisk):
            raise TypeError("risk must be an ActionRisk")
        if not isinstance(self.required, tuple) or any(not isinstance(item, str) or not item for item in self.required):
            raise TypeError("required must be a tuple of non-empty strings")
        if len(set(self.required)) != len(self.required):
            raise ValueError("required arguments must be unique")
        if not isinstance(self.argument_types, dict) or any(
            not isinstance(key, str) or not key or not isinstance(value, type)
            for key, value in self.argument_types.items()
        ):
            raise TypeError("argument_types must map names to Python types")
        if not callable(self.handler):
            raise TypeError("tool handler must be callable")


class ToolBroker:
    def __init__(self, policy: ActionPolicy, *, approval_authority: ActionApprovalAuthority | None = None) -> None:
        self.policy, self.approval_authority = policy, approval_authority
        self._tools: dict[str, ToolDefinition] = {}
        self._consumed_approvals: dict[str, float] = {}
        self._approval_lock = threading.Lock()

    def register(self, definition: ToolDefinition) -> None:
        if definition.name in self._tools:
            raise ValueError(f"duplicate tool: {definition.name}")
        if set(definition.required) - set(definition.argument_types):
            raise ValueError("required arguments must exist in argument_types")
        self._tools[definition.name] = definition

    def execute(self, name: str, arguments: dict[str, Any], *, role: str = "agent",
                approval: ActionApproval | None = None) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None or name in self.policy.denied_tools or name not in self.policy.allowed_tools:
            return {"ok": False, "decision": "deny", "error": "tool is unknown or not allowlisted"}
        if role not in self.policy.allowed_roles:
            return {"ok": False, "decision": "deny", "error": "role is not authorized"}
        if not isinstance(arguments, dict):
            return {"ok": False, "decision": "deny", "error": "arguments must be an object"}
        try:
            json.dumps(arguments, sort_keys=True, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError):
            return {"ok": False, "decision": "deny", "error": "arguments must be finite JSON values"}
        extra = set(arguments) - set(tool.argument_types)
        missing = set(tool.required) - set(arguments)
        if extra or missing:
            return {"ok": False, "decision": "deny", "error": f"invalid arguments; extra={sorted(extra)} missing={sorted(missing)}"}
        for key, value in arguments.items():
            expected = tool.argument_types[key]
            if (expected is int and isinstance(value, bool)) or not isinstance(value, expected):
                return {"ok": False, "decision": "deny", "error": f"argument {key} must be {expected.__name__}"}
        needs_approval = tool.risk in self.policy.approval_required_risks
        approved = bool(self.approval_authority and self.approval_authority.verify(approval, name, arguments))
        if needs_approval and not approved:
            return {"ok": False, "decision": "require_approval", "error": "action-bound approval required"}
        if needs_approval and approval is not None:
            # Consume a grant exactly once in this broker process. Durable deployments
            # must store approval consumption in a shared transactional database.
            with self._approval_lock:
                now = time.time()
                self._consumed_approvals = {
                    key: expiry for key, expiry in self._consumed_approvals.items() if expiry >= now
                }
                if approval.approval_id in self._consumed_approvals:
                    return {"ok": False, "decision": "deny", "error": "approval already consumed"}
                self._consumed_approvals[approval.approval_id] = approval.expires_at
        try:
            result = tool.handler(**arguments)
            return {"ok": True, "decision": "allow", "result": result,
                    "approval_id": approval.approval_id if approved and approval else None}
        except Exception as exc:
            return {"ok": False, "decision": "execution_error", "error": f"{type(exc).__name__}: {exc}"}
