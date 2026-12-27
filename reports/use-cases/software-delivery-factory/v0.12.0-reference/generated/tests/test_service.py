"""Application service and JSON-facing contract tests."""
import unittest
from riskguard.service import RiskAssessmentService


class RiskAssessmentServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = RiskAssessmentService()

    def test_service_assesses_json_case(self):
        result = self.service.assess({"case_id": "svc-1", "events": [
            {"event_id": "e1", "severity": "medium", "source": "monitor"}
        ]})
        self.assertEqual(result.to_dict()["case_id"], "svc-1")
        self.assertEqual(result.score, 15)

    def test_payload_rejects_unknown_fields(self):
        with self.assertRaises(ValueError):
            self.service.assess({"case_id": "x", "events": [], "approved": True})

    def test_batch_rejects_duplicate_case_ids(self):
        payloads = [{"case_id": "x", "events": []}] * 2
        with self.assertRaisesRegex(ValueError, "duplicate case_id"):
            self.service.assess_many(payloads)

    def test_events_must_be_json_array(self):
        with self.assertRaises(TypeError):
            self.service.assess({"case_id": "x", "events": {}})
