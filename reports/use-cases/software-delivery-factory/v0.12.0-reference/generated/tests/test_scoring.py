"""Unit tests for scoring boundaries and malformed data."""
import unittest
from riskguard.scoring import RiskScorer
from riskguard.policy import RiskPolicy


class RiskScorerTests(unittest.TestCase):
    def setUp(self):
        self.scorer = RiskScorer()

    def test_empty_event_stream_is_zero(self):
        assessment = self.scorer.score("case-empty", [])
        self.assertEqual((assessment.score, assessment.band, assessment.event_count), (0, "low", 0))

    def test_severity_weights_are_added(self):
        assessment = self.scorer.score("case-weights", [
            {"event_id": "1", "severity": "low"},
            {"event_id": "2", "severity": "high"},
        ])
        self.assertEqual(assessment.uncapped_score, 35)
        self.assertEqual(assessment.score, 35)

    def test_score_is_capped_at_one_hundred(self):
        events = [{"event_id": str(i), "severity": "critical"} for i in range(5)]
        assessment = self.scorer.score("case-cap", events)
        self.assertEqual(assessment.score, 100)
        self.assertEqual(assessment.uncapped_score, 250)

    def test_unknown_severity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported severity"):
            self.scorer.score("case-bad", [{"event_id": "1", "severity": "unclassified"}])

    def test_duplicate_event_ids_are_rejected(self):
        events = [{"event_id": "same", "severity": "low"}] * 2
        with self.assertRaisesRegex(ValueError, "unique"):
            self.scorer.score("case-dup", events)

    def test_non_mapping_event_is_rejected(self):
        with self.assertRaises(TypeError):
            self.scorer.score("case-type", ["not-an-event"])

    def test_risk_threshold_boundaries(self):
        policy = RiskPolicy()
        self.assertEqual([policy.classify(x) for x in (24, 25, 60, 85)],
                         ["low", "medium", "high", "critical"])

    def test_invalid_boolean_score_is_rejected(self):
        with self.assertRaises(ValueError):
            RiskPolicy().classify(True)

    def test_invalid_duplicate_policy_weights_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            RiskPolicy(weights=(("low", 1), ("low", 2)))

    def test_event_limit_is_enforced(self):
        scorer = RiskScorer(RiskPolicy(max_events_per_case=1))
        events = [
            {"event_id": "one", "severity": "low"},
            {"event_id": "two", "severity": "low"},
        ]
        with self.assertRaisesRegex(ValueError, "max_events_per_case"):
            scorer.score("case-limit", events)
