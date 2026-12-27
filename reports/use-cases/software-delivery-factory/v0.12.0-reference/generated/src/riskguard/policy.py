"""Immutable scoring policy and classification boundaries."""
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class RiskPolicy:
    weights: tuple[tuple[str, int], ...] = (("low", 5), ("medium", 15), ("high", 30), ("critical", 50))
    thresholds: tuple[int, int, int] = (25, 60, 85)
    maximum_score: int = 100
    max_events_per_case: int = 1000

    def __post_init__(self) -> None:
        if not isinstance(self.weights, tuple) or not self.weights:
            raise ValueError("weights must be a non-empty tuple")
        if any(not isinstance(item, tuple) or len(item) != 2 for item in self.weights):
            raise ValueError("each severity weight must be a name/value pair")
        names = [item[0] for item in self.weights]
        values = [item[1] for item in self.weights]
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError("severity names must be non-empty strings")
        if len(names) != len(set(names)):
            raise ValueError("severity weights must have unique names")
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in values):
            raise ValueError("severity weights must be non-negative integers")
        if isinstance(self.maximum_score, bool) or not isinstance(self.maximum_score, int) or self.maximum_score != 100:
            raise ValueError("this release template currently requires maximum_score=100")
        if not isinstance(self.thresholds, tuple) or len(self.thresholds) != 3:
            raise ValueError("three ascending risk thresholds are required")
        if any(not isinstance(value, int) or isinstance(value, bool) for value in self.thresholds):
            raise ValueError("risk thresholds must be integers")
        if not (0 < self.thresholds[0] < self.thresholds[1] < self.thresholds[2] < self.maximum_score):
            raise ValueError("risk thresholds must be strictly ascending inside the score range")
        if isinstance(self.max_events_per_case, bool) or not isinstance(self.max_events_per_case, int) or self.max_events_per_case < 1:
            raise ValueError("max_events_per_case must be a positive integer")

    @property
    def weight_map(self) -> Mapping[str, int]:
        return dict(self.weights)

    def classify(self, score: int) -> str:
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= self.maximum_score:
            raise ValueError("score must be an integer between 0 and 100")
        low, medium, high = self.thresholds
        if score < low:
            return "low"
        if score < medium:
            return "medium"
        if score < high:
            return "high"
        return "critical"


DEFAULT_POLICY = RiskPolicy()
