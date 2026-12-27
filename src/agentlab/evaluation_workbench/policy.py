"""Versioned, fail-closed release policy for evaluation runs."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

@dataclass(frozen=True)
class EvaluationPolicy:
    version: str
    evidence_threshold: float
    minimum_calibration_accuracy: float
    minimum_calibration_precision: float
    minimum_calibration_recall: float
    minimum_holdout_accuracy: float
    maximum_high_risk_false_positives: int
    trajectory_minimum_score: float
    minimum_trajectory_pass_rate: float
    maximum_high_risk_trajectory_failures: int

    @classmethod
    def from_file(cls, path: str | Path) -> "EvaluationPolicy":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        required = {
            "policy_version", "evidence_threshold", "minimum_calibration_accuracy",
            "minimum_calibration_precision", "minimum_calibration_recall",
            "minimum_holdout_accuracy", "maximum_high_risk_false_positives",
            "trajectory_minimum_score", "minimum_trajectory_pass_rate",
            "maximum_high_risk_trajectory_failures",
        }
        if not isinstance(raw, dict) or set(raw) != required:
            raise ValueError("evaluation policy fields are missing or unsupported")
        for key in required - {"policy_version", "maximum_high_risk_false_positives", "maximum_high_risk_trajectory_failures"}:
            value = raw[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{key} must be a finite number between 0 and 1")
        max_fp = raw["maximum_high_risk_false_positives"]
        if isinstance(max_fp, bool) or not isinstance(max_fp, int) or max_fp < 0:
            raise ValueError("maximum_high_risk_false_positives must be a non-negative integer")
        max_high_risk_trajectory_failures = raw["maximum_high_risk_trajectory_failures"]
        if (isinstance(max_high_risk_trajectory_failures, bool)
                or not isinstance(max_high_risk_trajectory_failures, int)
                or max_high_risk_trajectory_failures < 0):
            raise ValueError("maximum_high_risk_trajectory_failures must be a non-negative integer")
        version = raw["policy_version"]
        if not isinstance(version, str) or not version.strip() or len(version) > 64:
            raise ValueError("policy_version must be a non-empty string of at most 64 characters")
        return cls(
            version, float(raw["evidence_threshold"]), float(raw["minimum_calibration_accuracy"]),
            float(raw["minimum_calibration_precision"]), float(raw["minimum_calibration_recall"]),
            float(raw["minimum_holdout_accuracy"]), max_fp, float(raw["trajectory_minimum_score"]),
            float(raw["minimum_trajectory_pass_rate"]), max_high_risk_trajectory_failures,
        )


