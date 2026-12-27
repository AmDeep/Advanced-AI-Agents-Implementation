"""Typed contracts for the spec-to-release software factory."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    statement: str
    acceptance_test: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class ReleaseBrief:
    project_id: str
    display_name: str
    purpose: str
    requirements: tuple[Requirement, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "display_name": self.display_name,
            "purpose": self.purpose,
            "requirements": [item.to_dict() for item in self.requirements],
        }


@dataclass(frozen=True)
class FactoryPolicy:
    """Fail-closed generation and validation limits."""

    max_requirements: int = 20
    max_generated_files: int = 24
    max_source_bytes: int = 80_000
    test_timeout_seconds: float = 30.0
    compile_timeout_seconds: float = 10.0
    max_output_bytes: int = 200_000
    max_memory_bytes: int = 512 * 1024 * 1024
    max_cpu_seconds: int = 10
    allowed_source_imports: frozenset[str] = frozenset({
        "collections.abc", "dataclasses", "typing", "json", "argparse", "pathlib", "sys",
    })
    allowed_test_imports: frozenset[str] = frozenset({"unittest", "pathlib", "sys", "json"})

    def __post_init__(self) -> None:
        integer_fields = (
            "max_requirements", "max_generated_files", "max_source_bytes", "max_output_bytes",
            "max_memory_bytes", "max_cpu_seconds",
        )
        for name in integer_fields:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("test_timeout_seconds", "compile_timeout_seconds"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"{name} must be positive")
        for name in ("allowed_source_imports", "allowed_test_imports"):
            value = getattr(self, name)
            if not isinstance(value, frozenset) or any(not item or not isinstance(item, str) for item in value):
                raise ValueError(f"{name} must be a frozenset of import names")


@dataclass(frozen=True)
class BuildPlan:
    project_id: str
    package_name: str
    requirement_ids: tuple[str, ...]
    planned_files: tuple[str, ...]
    quality_gates: tuple[str, ...]
    generator_version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GateOutcome:
    name: str
    passed: bool
    status: str
    duration_ms: float
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratedArtifact:
    path: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class FactoryRun:
    project_id: str
    status: str
    output_dir: Path
    gates: tuple[GateOutcome, ...]
    artifacts: tuple[GeneratedArtifact, ...]
    duration_ms: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "status": self.status,
            "output_dir": ".",
            "gate_count": len(self.gates),
            "passed_gates": sum(item.passed for item in self.gates),
            "failed_gates": sum(not item.passed for item in self.gates),
            "gates": [item.to_dict() for item in self.gates],
            "artifact_count": len(self.artifacts),
            "artifacts": [asdict(item) for item in self.artifacts],
            "duration_ms": self.duration_ms,
        }
