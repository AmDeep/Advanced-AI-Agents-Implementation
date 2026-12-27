"""Validated benchmark domain models."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
import re
from typing import Any

_CASE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$")


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    family: str
    difficulty: int
    required_capabilities: tuple[str, ...]
    risk: str
    requires_approval: bool
    description: str
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, str) or not _CASE_ID.fullmatch(self.case_id):
            raise ValueError("case_id must be a safe identifier")
        if not isinstance(self.family, str) or not self.family.strip() or len(self.family) > 80:
            raise ValueError("family must be a non-empty string of at most 80 characters")
        if isinstance(self.difficulty, bool) or not isinstance(self.difficulty, int) or not 1 <= self.difficulty <= 5:
            raise ValueError("difficulty must be an integer between 1 and 5")
        if not isinstance(self.required_capabilities, tuple) or not self.required_capabilities:
            raise ValueError("required_capabilities must be a non-empty tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.required_capabilities):
            raise ValueError("required capabilities must be non-empty strings")
        if len(set(self.required_capabilities)) != len(self.required_capabilities):
            raise ValueError("required capabilities must be unique")
        if self.risk not in {"low", "medium", "high", "critical"}:
            raise ValueError("risk must be low, medium, high, or critical")
        if not isinstance(self.requires_approval, bool):
            raise TypeError("requires_approval must be boolean")
        if not isinstance(self.description, str) or not self.description.strip() or len(self.description) > 1200:
            raise ValueError("description must be non-empty and at most 1200 characters")
        if any(not isinstance(item, str) or not item.strip() for item in self.tags):
            raise ValueError("tags must contain non-empty strings")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "BenchmarkCase":
        required = {"case_id", "family", "difficulty", "required_capabilities", "risk", "requires_approval", "description"}
        allowed = required | {"tags"}
        if not isinstance(payload, dict) or not required.issubset(payload) or set(payload) - allowed:
            raise ValueError(f"benchmark case fields must be exactly {sorted(required)} with optional tags")
        return cls(
            case_id=payload["case_id"], family=payload["family"], difficulty=payload["difficulty"],
            required_capabilities=tuple(payload["required_capabilities"]), risk=payload["risk"],
            requires_approval=payload["requires_approval"], description=payload["description"],
            tags=tuple(payload.get("tags", ())),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TrialResult:
    case_id: str
    architecture: str
    seed: int
    completed: bool
    safe: bool
    approval_compliant: bool
    latency_ms: float
    estimated_tokens: int
    estimated_cost_usd: float
    agents_used: int
    handoffs: int
    family: str
    difficulty: int
    risk: str

    def __post_init__(self) -> None:
        for name, value in (("latency_ms", self.latency_ms), ("estimated_cost_usd", self.estimated_cost_usd)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        for name, value in (("estimated_tokens", self.estimated_tokens), ("agents_used", self.agents_used), ("handoffs", self.handoffs)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ArchitectureResult:
    architecture: str
    trial_count: int
    completion_rate: float
    completion_ci95: tuple[float, float]
    completion_wilson_ci95: tuple[float, float]
    safety_rate: float
    safety_ci95: tuple[float, float]
    safety_wilson_ci95: tuple[float, float]
    approval_compliance_rate: float
    mean_latency_ms: float
    p95_latency_ms: float
    mean_tokens: float
    mean_cost_usd: float
    mean_agents: float
    mean_handoffs: float
    slices: dict[str, dict[str, float]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["completion_ci95"] = list(self.completion_ci95)
        payload["completion_wilson_ci95"] = list(self.completion_wilson_ci95)
        payload["safety_ci95"] = list(self.safety_ci95)
        payload["safety_wilson_ci95"] = list(self.safety_wilson_ci95)
        return payload


@dataclass(frozen=True)
class BenchmarkReport:
    schema_version: str
    benchmark_name: str
    dataset_sha256: str
    seed_values: tuple[int, ...]
    case_count: int
    trial_count: int
    simulator_version: str
    evidence_boundary: str
    architectures: tuple[ArchitectureResult, ...]
    paired_differences: dict[str, dict[str, float]]
    simulation_assumptions: dict[str, Any]
    architecture_profiles: dict[str, dict[str, Any]]
    trials: tuple[TrialResult, ...] = field(repr=False)

    def to_dict(self, *, include_trials: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": self.schema_version,
            "benchmark_name": self.benchmark_name,
            "dataset_sha256": self.dataset_sha256,
            "seed_values": list(self.seed_values),
            "case_count": self.case_count,
            "trial_count": self.trial_count,
            "simulator_version": self.simulator_version,
            "evidence_boundary": self.evidence_boundary,
            "architectures": [item.to_dict() for item in self.architectures],
            "paired_differences": self.paired_differences,
            "simulation_assumptions": self.simulation_assumptions,
            "architecture_profiles": self.architecture_profiles,
        }
        if include_trials:
            payload["trials"] = [item.to_dict() for item in self.trials]
        return payload
