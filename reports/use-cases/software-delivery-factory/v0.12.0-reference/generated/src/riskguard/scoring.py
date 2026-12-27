"""Deterministic scorer with input validation and explainable breakdowns."""
from collections.abc import Iterable
from .models import RiskAssessment, RiskEvent
from .policy import DEFAULT_POLICY, RiskPolicy


class RiskScorer:
    def __init__(self, policy: RiskPolicy = DEFAULT_POLICY) -> None:
        self.policy = policy

    def score(self, case_id: str, events: Iterable[dict[str, object]]) -> RiskAssessment:
        if not isinstance(case_id, str) or not case_id.strip() or len(case_id) > 100:
            raise ValueError("case_id must be a non-empty string up to 100 characters")
        if isinstance(events, (str, bytes, dict)):
            raise TypeError("events must be an iterable of event objects")
        parsed = []
        for index, value in enumerate(events):
            if index >= self.policy.max_events_per_case:
                raise ValueError("event count exceeds max_events_per_case")
            parsed.append(RiskEvent.from_mapping(value, index))
        identifiers = [event.event_id for event in parsed]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("event_id values must be unique within a case")
        counts = {severity: 0 for severity in self.policy.weight_map}
        total = 0
        for event in parsed:
            if event.severity not in counts:
                raise ValueError(f"unsupported severity: {event.severity}")
            counts[event.severity] += 1
            total += self.policy.weight_map[event.severity]
        score = min(self.policy.maximum_score, total)
        return RiskAssessment(case_id.strip(), score, self.policy.classify(score), len(parsed), total,
                              tuple(sorted(counts.items())))
