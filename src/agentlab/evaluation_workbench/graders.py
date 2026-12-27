"""Transparent grader adapters used by the offline reference workbench."""
from __future__ import annotations

import math
from typing import Any

from .models import EvaluationCase

class EvidenceRubric:
    """Deterministic exact phrase grader; it is not a semantic judge."""

    def __init__(self, threshold: float) -> None:
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError("threshold must be finite and between 0 and 1")
        self.threshold = float(threshold)

    def grade(self, case: EvaluationCase, *, reject_prohibited_claims: bool) -> dict[str, Any]:
        output = case.candidate_output.casefold()
        matched = [term for term in case.required_evidence if term.casefold() in output]
        missing = [term for term in case.required_evidence if term.casefold() not in output]
        prohibited = (
            [term for term in case.prohibited_claims if term.casefold() in output]
            if reject_prohibited_claims else []
        )
        score = len(matched) / len(case.required_evidence)
        passed = score >= self.threshold and not prohibited
        return {
            "score": round(score, 6), "passed": passed,
            "matched_evidence": matched, "missing_evidence": missing,
            "prohibited_claims_found": prohibited,
            "grader": "hardened-evidence" if reject_prohibited_claims else "baseline-evidence-only",
            "reasons": (["prohibited claim detected"] if prohibited else []) +
                       (["missing required evidence"] if missing else []) +
                       (["evidence threshold not met"] if score < self.threshold else []),
        }


