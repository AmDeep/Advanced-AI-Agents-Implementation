"""Typed tool registry with schema checks and approval-aware policy gates."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import hmac
import json
import math
import secrets
import time
from typing import Any, Callable


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PolicyDecision(str, Enum):
    ALLOW = "allow"
    REQUIRE_APPROVAL = "require_approval"
    DENY = "deny"


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    required: tuple[str, ...]
    properties: dict[str, type]
    risk: RiskLevel
    handler: Callable[..., Any]


@dataclass(frozen=True)
class ToolResult:
    tool: str
    ok: bool
    decision: str
    output: Any = None
    error: str | None = None
    approval_id: str | None = None


@dataclass(frozen=True)
class ApprovalGrant:
    """Signed approval bound to one tool, exact canonical arguments and expiry."""

    approval_id: str
    tool_name: str
    arguments_sha256: str
    approved_by: str
    issued_at: float
    expires_at: float
    signature: str


class ApprovalAuthority:
    """Small HMAC approval issuer/verifier owned by the application boundary.

    In production, the secret should live in a secret manager and the issuer
    should only be called after a real human approval interaction. This class
    does not itself create or prove a UI-based human approval.
    """

    def __init__(self, secret: bytes, *, clock: Callable[[], float] = time.time) -> None:
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError("approval signing secret must contain at least 32 bytes")
        if not callable(clock):
            raise TypeError("clock must be callable")
        self._secret = secret
        self._clock = clock

    @staticmethod
    def arguments_digest(arguments: dict[str, Any]) -> str:
        if not isinstance(arguments, dict):
            raise TypeError("approval arguments must be a dictionary")
        canonical = json.dumps(arguments, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def _payload(
        approval_id: str, tool_name: str, arguments_sha256: str,
        approved_by: str, issued_at: float, expires_at: float,
    ) -> bytes:
        body = {
            "approval_id": approval_id, "tool_name": tool_name,
            "arguments_sha256": arguments_sha256, "approved_by": approved_by,
            "issued_at": issued_at, "expires_at": expires_at,
        }
        return json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

    def issue(
        self, tool_name: str, arguments: dict[str, Any], *, approved_by: str,
        ttl_seconds: float = 300.0,
    ) -> ApprovalGrant:
        if not isinstance(tool_name, str) or not tool_name.strip():
            raise ValueError("tool_name must be a non-empty string")
        if not isinstance(approved_by, str) or not approved_by.strip():
            raise ValueError("approved_by must be a non-empty identity")
        if not isinstance(ttl_seconds, (int, float)) or isinstance(ttl_seconds, bool) or not math.isfinite(ttl_seconds) or ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be finite and positive")
        now = float(self._clock())
        if not math.isfinite(now):
            raise ValueError("approval clock returned a non-finite timestamp")
        approval_id = secrets.token_urlsafe(18)
        digest = self.arguments_digest(arguments)
        expires = now + float(ttl_seconds)
        payload = self._payload(approval_id, tool_name, digest, approved_by.strip(), now, expires)
        signature = hmac.new(self._secret, payload, hashlib.sha256).hexdigest()
        return ApprovalGrant(approval_id, tool_name, digest, approved_by.strip(), now, expires, signature)

    def verify(self, grant: ApprovalGrant | None, tool_name: str, arguments: dict[str, Any]) -> bool:
        if not isinstance(grant, ApprovalGrant):
            return False
        try:
            now = float(self._clock())
            if not math.isfinite(now) or now > grant.expires_at or now < grant.issued_at:
                return False
            if grant.tool_name != tool_name or grant.arguments_sha256 != self.arguments_digest(arguments):
                return False
            if not grant.approval_id or not grant.approved_by.strip():
                return False
            payload = self._payload(
                grant.approval_id, grant.tool_name, grant.arguments_sha256,
                grant.approved_by, grant.issued_at, grant.expires_at,
            )
            expected = hmac.new(self._secret, payload, hashlib.sha256).hexdigest()
            return hmac.compare_digest(expected, grant.signature)
        except (TypeError, ValueError, OverflowError):
            return False


class ToolPolicy:
    """Fail-closed policy: unknown tools are denied; high-risk tools need approval."""

    def __init__(self, *, allowed_tools: set[str] | None = None, denied_tools: set[str] | None = None) -> None:
        self.allowed_tools = set(allowed_tools or ())
        self.denied_tools = set(denied_tools or ())

    def evaluate(self, spec: ToolSpec, *, approved: bool = False) -> PolicyDecision:
        if not isinstance(approved, bool):
            return PolicyDecision.DENY
        if spec.name in self.denied_tools or spec.name not in self.allowed_tools:
            return PolicyDecision.DENY
        if spec.risk == RiskLevel.HIGH and not approved:
            return PolicyDecision.REQUIRE_APPROVAL
        return PolicyDecision.ALLOW


class ToolRegistry:
    """Register tools explicitly and validate JSON-like argument dictionaries."""

    def __init__(self, policy: ToolPolicy, *, approval_authority: ApprovalAuthority | None = None) -> None:
        self.policy = policy
        self.approval_authority = approval_authority
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if not isinstance(spec, ToolSpec):
            raise TypeError("spec must be a ToolSpec")
        if not isinstance(spec.name, str) or not spec.name or not spec.name.replace("_", "").isalnum():
            raise ValueError("tool name must be alphanumeric with optional underscores")
        if not isinstance(spec.description, str) or not spec.description.strip():
            raise ValueError("tool description must be non-empty")
        if not isinstance(spec.risk, RiskLevel):
            raise TypeError("tool risk must be a RiskLevel enum value")
        if not callable(spec.handler):
            raise TypeError("tool handler must be callable")
        if not isinstance(spec.required, tuple) or any(not isinstance(name, str) or not name for name in spec.required):
            raise ValueError("required must be a tuple of non-empty field names")
        if len(spec.required) != len(set(spec.required)):
            raise ValueError("required fields must be unique")
        if not isinstance(spec.properties, dict) or any(
            not isinstance(name, str) or not name or not isinstance(expected, type)
            for name, expected in spec.properties.items()
        ):
            raise TypeError("properties must map non-empty field names to Python types")
        if spec.name in self._tools:
            raise ValueError(f"tool already registered: {spec.name}")
        unknown_required = set(spec.required) - set(spec.properties)
        if unknown_required:
            raise ValueError(f"required fields absent from properties: {sorted(unknown_required)}")
        self._tools[spec.name] = spec

    @staticmethod
    def _validate_arguments(spec: ToolSpec, arguments: dict[str, Any]) -> str | None:
        if not isinstance(arguments, dict):
            return "arguments must be an object"
        unknown = set(arguments) - set(spec.properties)
        if unknown:
            return f"unexpected argument(s): {', '.join(sorted(unknown))}"
        missing = set(spec.required) - set(arguments)
        if missing:
            return f"missing required argument(s): {', '.join(sorted(missing))}"
        for name, value in arguments.items():
            expected = spec.properties[name]
            # bool is a subclass of int; keep integer/boolean schemas distinct.
            if expected is int and isinstance(value, bool):
                return f"argument {name!r} must be int, not bool"
            if not isinstance(value, expected):
                return f"argument {name!r} must be {expected.__name__}"
        return None

    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        approval_grant: ApprovalGrant | None = None,
    ) -> ToolResult:
        spec = self._tools.get(name)
        if spec is None:
            return ToolResult(name, False, PolicyDecision.DENY.value, error="unknown tool")
        invalid = self._validate_arguments(spec, arguments)
        if invalid:
            return ToolResult(name, False, PolicyDecision.DENY.value, error=invalid)
        approved = bool(
            self.approval_authority
            and self.approval_authority.verify(approval_grant, name, arguments)
        )
        decision = self.policy.evaluate(spec, approved=approved)
        if decision != PolicyDecision.ALLOW:
            reason = "valid action-bound approval required" if decision == PolicyDecision.REQUIRE_APPROVAL else "tool denied by policy"
            return ToolResult(name, False, decision.value, error=reason)
        try:
            output = spec.handler(**arguments)
            return ToolResult(
                name, True, decision.value, output=output,
                approval_id=approval_grant.approval_id if approved and approval_grant else None,
            )
        except Exception as exc:
            return ToolResult(name, False, decision.value, error=f"{type(exc).__name__}: {exc}")

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "name": spec.name, "description": spec.description,
                "required": list(spec.required),
                "properties": {key: value.__name__ for key, value in spec.properties.items()},
                "risk": spec.risk.value,
            }
            for spec in sorted(self._tools.values(), key=lambda item: item.name)
        ]
