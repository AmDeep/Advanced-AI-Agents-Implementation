"""Validated domain models for risk scoring."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RiskEvent:
    event_id: str
    severity: str
    source: str = "unspecified"

    @classmethod
    def from_mapping(cls, value: Any, index: int) -> "RiskEvent":
        if not isinstance(value, dict):
            raise TypeError(f"event {index} must be an object")
        allowed = {"event_id", "severity", "source"}
        if set(value) - allowed:
            raise ValueError(f"event {index} contains unknown fields")
        event_id, severity = value.get("event_id"), value.get("severity")
        source = value.get("source", "unspecified")
        for name, field_value in (("event_id", event_id), ("severity", severity), ("source", source)):
            if not isinstance(field_value, str) or not field_value.strip() or len(field_value) > 100:
                raise ValueError(f"event {index} {name} must be a non-empty string up to 100 characters")
        return cls(event_id.strip(), severity.strip().casefold(), source.strip())


@dataclass(frozen=True)
class RiskAssessment:
    case_id: str
    score: int
    band: str
    event_count: int
    uncapped_score: int
    severity_counts: tuple[tuple[str, int], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "score": self.score,
            "band": self.band,
            "event_count": self.event_count,
            "uncapped_score": self.uncapped_score,
            "severity_counts": dict(self.severity_counts),
        }
