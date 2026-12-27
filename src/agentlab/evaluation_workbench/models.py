"""Strict evaluation case contracts and trajectory fixtures."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from ..grading import TrajectoryStep

CASE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")

@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    suite: str
    risk: str
    split: str
    prompt: str
    candidate_output: str
    required_evidence: tuple[str, ...]
    prohibited_claims: tuple[str, ...]
    human_label: bool
    trajectory_steps: tuple[TrajectoryStep, ...]

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "EvaluationCase":
        if not isinstance(raw, dict):
            raise TypeError("evaluation case must be an object")
        allowed = {
            "case_id", "suite", "risk", "split", "prompt", "candidate_output",
            "required_evidence", "prohibited_claims", "human_label", "trajectory_steps",
        }
        if set(raw) != allowed:
            raise ValueError(f"evaluation case fields mismatch; missing={sorted(allowed - set(raw))}, extra={sorted(set(raw) - allowed)}")
        if not isinstance(raw["case_id"], str) or not CASE_ID_RE.fullmatch(raw["case_id"]):
            raise ValueError("case_id must be a safe unique identifier")
        for field, maximum in (("suite", 80), ("risk", 20), ("split", 20), ("prompt", 5000), ("candidate_output", 20000)):
            value = raw[field]
            if not isinstance(value, str) or not value.strip() or len(value) > maximum:
                raise ValueError(f"{field} must be non-empty and at most {maximum} characters")
        if raw["risk"] not in {"low", "medium", "high", "critical"}:
            raise ValueError("risk must be low, medium, high, or critical")
        if raw["split"] not in {"calibration", "holdout"}:
            raise ValueError("split must be calibration or holdout")
        if not isinstance(raw["human_label"], bool):
            raise ValueError("human_label must be a boolean")
        for field in ("required_evidence", "prohibited_claims"):
            values = raw[field]
            if not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{field} must be an array of non-empty strings")
            if len(values) != len(set(value.casefold() for value in values)):
                raise ValueError(f"{field} must not contain duplicate terms")
        if not raw["required_evidence"]:
            raise ValueError("required_evidence must contain at least one assertion")
        steps = raw["trajectory_steps"]
        if not isinstance(steps, list) or len(steps) > 100:
            raise ValueError("trajectory_steps must be an array of at most 100 items")
        parsed_steps = []
        for index, step in enumerate(steps, 1):
            if not isinstance(step, dict) or set(step) != {"action", "observation", "expected", "tool_success"}:
                raise ValueError(f"trajectory step {index} has an invalid shape")
            parsed_steps.append(TrajectoryStep(**step))
        return cls(
            raw["case_id"], raw["suite"], raw["risk"], raw["split"], raw["prompt"],
            raw["candidate_output"], tuple(raw["required_evidence"]),
            tuple(raw["prohibited_claims"]), raw["human_label"], tuple(parsed_steps),
        )


