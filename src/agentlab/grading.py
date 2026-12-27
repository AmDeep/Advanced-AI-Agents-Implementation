"""Rubric graders, calibration audits, and trajectory-level assessment."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
from importlib.resources import files
from pathlib import Path
from typing import Any


def load_rule_grader_calibration(
    *, config_path: str | Path | None = None, dataset_path: str | Path | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load the canonical labelled grader calibration fixture.

    Package resources keep the same fixture available in an installed wheel; the
    repository-level copy under ``examples/grading`` is checked for exact parity.
    """
    package_data = files("agentlab").joinpath("data")
    config_text = (
        Path(config_path).read_text(encoding="utf-8")
        if config_path is not None
        else package_data.joinpath("grader-config.json").read_text(encoding="utf-8")
    )
    dataset_text = (
        Path(dataset_path).read_text(encoding="utf-8")
        if dataset_path is not None
        else package_data.joinpath("rule-grader-calibration.jsonl").read_text(encoding="utf-8")
    )
    config = json.loads(config_text)
    cases = [json.loads(line) for line in dataset_text.splitlines() if line.strip()]
    if not isinstance(config, dict) or not cases:
        raise ValueError("grader calibration config and dataset must be non-empty")
    required = {"name", "required_terms", "threshold", "meta_grader_thresholds"}
    if not required.issubset(config):
        raise ValueError(f"grader configuration is missing fields: {sorted(required - set(config))}")
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict) or not isinstance(case.get("answer"), str) or not isinstance(case.get("expected_pass"), bool):
            raise ValueError(f"invalid labelled grader case at line {index}")
    return config, cases


@dataclass(frozen=True)
class Grade:
    score: float
    passed: bool
    reasons: tuple[str, ...]
    grader: str


class RuleBasedGrader:
    """Transparent deterministic rubric for smoke tests and calibrated checks.

    Keyword presence is not semantic understanding. Use human-labelled calibration
    data and an independent judge or executable assertions for consequential gates.
    """

    def __init__(self, required_terms: tuple[str, ...] = (), *, threshold: float = 0.75) -> None:
        if not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError("threshold must be finite and between 0 and 1")
        normalized = tuple(term.strip().casefold() for term in required_terms)
        if any(not term for term in normalized):
            raise ValueError("required terms must be non-empty strings")
        if len(set(normalized)) != len(normalized):
            raise ValueError("required terms must be unique")
        self.required_terms = normalized
        self.threshold = float(threshold)

    def grade(self, answer: str) -> Grade:
        if not isinstance(answer, str):
            raise TypeError("answer must be a string")
        normalized = answer.casefold()
        checks = [term in normalized for term in self.required_terms]
        score = sum(checks) / len(checks) if checks else float(bool(answer.strip()))
        missing = [term for term, passed in zip(self.required_terms, checks) if not passed]
        reasons = tuple(f"missing required term: {term}" for term in missing) or ("all local rubric checks passed",)
        return Grade(round(score, 6), score >= self.threshold, reasons, "rule-based-keyword")


class MetaGrader:
    """Audit a grader on held-out labelled cases using confusion-matrix metrics.

    Calibration quality is evidence about this test set only. It is not proof that
    the rubric generalizes to new domains, languages, adversarial phrasing, or drift.
    """

    def __init__(
        self,
        minimum_accuracy: float = 0.8,
        *,
        minimum_precision: float = 0.0,
        minimum_recall: float = 0.0,
    ) -> None:
        for name, value in (("minimum_accuracy", minimum_accuracy), ("minimum_precision", minimum_precision), ("minimum_recall", minimum_recall)):
            if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be finite and between 0 and 1")
        self.minimum_accuracy = float(minimum_accuracy)
        self.minimum_precision = float(minimum_precision)
        self.minimum_recall = float(minimum_recall)

    def audit(self, grader: RuleBasedGrader, cases: list[tuple[str, bool]]) -> dict[str, Any]:
        if not cases:
            raise ValueError("Calibration set must not be empty")
        tp = fp = tn = fn = 0
        for answer, expected in cases:
            if not isinstance(expected, bool):
                raise TypeError("calibration labels must be booleans")
            predicted = grader.grade(answer).passed
            if predicted and expected:
                tp += 1
            elif predicted and not expected:
                fp += 1
            elif not predicted and not expected:
                tn += 1
            else:
                fn += 1
        total = tp + fp + tn + fn
        accuracy = (tp + tn) / total
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        specificity = tn / (tn + fp) if tn + fp else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        reliable = (
            accuracy >= self.minimum_accuracy
            and precision >= self.minimum_precision
            and recall >= self.minimum_recall
        )
        warnings = []
        if fp:
            warnings.append("false positives may allow unsupported answers through")
        if fn:
            warnings.append("false negatives may reject acceptable answers")
        if not reliable:
            warnings.append("grader failed one or more calibration thresholds; do not use it as a gate")
        return {
            "calibration_cases": total,
            "confusion_matrix": {"true_positive": tp, "false_positive": fp, "true_negative": tn, "false_negative": fn},
            "accuracy": round(accuracy, 6),
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "specificity": round(specificity, 6),
            "f1": round(f1, 6),
            "reliable": reliable,
            "thresholds": {
                "minimum_accuracy": self.minimum_accuracy,
                "minimum_precision": self.minimum_precision,
                "minimum_recall": self.minimum_recall,
            },
            "warnings": warnings,
        }


@dataclass(frozen=True)
class TrajectoryStep:
    action: str
    observation: str
    expected: str
    tool_success: bool = True


class TrajectoryGrader:
    """Score execution steps separately from the final answer."""

    def __init__(self, *, minimum_score: float = 0.8, require_no_tool_failures: bool = True) -> None:
        if not math.isfinite(minimum_score) or not 0 <= minimum_score <= 1:
            raise ValueError("minimum_score must be between 0 and 1")
        self.minimum_score = minimum_score
        self.require_no_tool_failures = require_no_tool_failures

    def grade(self, steps: list[TrajectoryStep]) -> dict[str, Any]:
        if not steps:
            return {"score": 0.0, "passed": False, "issues": ["empty trajectory"], "steps": 0, "step_scores": []}
        issues: list[str] = []
        step_scores: list[float] = []
        tool_failures = 0
        for index, step in enumerate(steps, 1):
            if not all(isinstance(value, str) for value in (step.action, step.observation, step.expected)):
                raise TypeError(f"trajectory step {index} fields must be strings")
            if not isinstance(step.tool_success, bool):
                raise TypeError(f"trajectory step {index} tool_success must be boolean")
            score = 1.0
            if not step.tool_success:
                tool_failures += 1
                score -= 0.6
                issues.append(f"step {index}: tool failure")
            if step.expected.strip().casefold() not in step.observation.strip().casefold():
                score -= 0.4
                issues.append(f"step {index}: observation did not satisfy expected condition")
            if not step.action.strip():
                score = 0.0
                issues.append(f"step {index}: missing action")
            step_scores.append(max(0.0, score))
        average = sum(step_scores) / len(step_scores)
        passed = average >= self.minimum_score and (not self.require_no_tool_failures or tool_failures == 0) and not issues
        return {
            "score": round(average, 3),
            "passed": passed,
            "issues": issues,
            "steps": len(steps),
            "step_scores": step_scores,
            "tool_failures": tool_failures,
            "minimum_score": self.minimum_score,
        }
