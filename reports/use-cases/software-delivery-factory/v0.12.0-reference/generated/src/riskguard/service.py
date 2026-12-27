"""Application service for one or more risk cases."""
from collections.abc import Iterable
from .models import RiskAssessment
from .scoring import RiskScorer


class RiskAssessmentService:
    def __init__(self, scorer: RiskScorer | None = None) -> None:
        self.scorer = scorer or RiskScorer()

    def assess(self, payload: dict[str, object]) -> RiskAssessment:
        if not isinstance(payload, dict) or set(payload) != {"case_id", "events"}:
            raise ValueError("case payload must contain exactly case_id and events")
        events = payload["events"]
        if not isinstance(events, list):
            raise TypeError("events must be a JSON array")
        return self.scorer.score(payload["case_id"], events)

    def assess_many(self, payloads: Iterable[dict[str, object]]) -> list[RiskAssessment]:
        results = []
        seen: set[str] = set()
        for payload in payloads:
            result = self.assess(payload)
            if result.case_id in seen:
                raise ValueError(f"duplicate case_id: {result.case_id}")
            seen.add(result.case_id)
            results.append(result)
        return results
