import csv
import tempfile
import unittest
from pathlib import Path

from agentlab.data_quality import remediate_csv
from agentlab.grading import MetaGrader, RuleBasedGrader, TrajectoryGrader, TrajectoryStep


class DeepGradingAndDataQualityTests(unittest.TestCase):
    def test_meta_grader_reports_false_positive_and_false_negative(self):
        grader = RuleBasedGrader(("verified",), threshold=1.0)
        result = MetaGrader(0.7, minimum_precision=0.6, minimum_recall=0.6).audit(grader, [
            ("verified result", True),
            ("verified claim", False),
            ("unsupported result", True),
            ("unsupported claim", False),
        ])
        self.assertEqual(result["confusion_matrix"], {
            "true_positive": 1, "false_positive": 1, "true_negative": 1, "false_negative": 1,
        })
        self.assertEqual(result["accuracy"], 0.5)
        self.assertFalse(result["reliable"])
        self.assertEqual(len(result["warnings"]), 3)

    def test_rule_grader_validates_threshold_and_terms(self):
        for value in (-0.1, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                RuleBasedGrader(("ok",), threshold=value)
        with self.assertRaises(ValueError):
            RuleBasedGrader(("ok", "ok"))

    def test_trajectory_grader_reports_score_and_tool_failures(self):
        result = TrajectoryGrader(minimum_score=0.9).grade([
            TrajectoryStep("call read tool", "tool returned expected", "expected", True),
            TrajectoryStep("call write tool", "tool failed", "complete", False),
        ])
        self.assertEqual(result["steps"], 2)
        self.assertEqual(result["tool_failures"], 1)
        self.assertFalse(result["passed"])

    def test_data_quality_passed_allows_explained_quarantine(self):
        source = Path(__file__).resolve().parents[1] / "examples/projects/invoice-quality/input/invoices.csv"
        result = remediate_csv(source)
        self.assertTrue(result.passed)
        self.assertGreater(len(result.quarantined_rows), 0)

    def test_duplicate_timestamp_ordering_is_timezone_aware(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invoices.csv"
            headers = ["invoice_id", "customer_id", "amount", "currency", "invoice_date", "status", "updated_at"]
            rows = [
                ["INV-1", "C-1", "10.00", "USD", "2026-12-01", "paid", "2026-12-01T10:00:00+03:00"],
                ["INV-1", "C-1", "20.00", "USD", "2026-12-01", "paid", "2026-12-01T08:00:00Z"],
            ]
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(headers)
                writer.writerows(rows)
            result = remediate_csv(path)
            self.assertEqual(len(result.retained_rows), 1)
            self.assertEqual(result.retained_rows[0]["amount"], "20.00")
            self.assertEqual(result.duplicates_removed, 1)
            self.assertTrue(result.passed)


if __name__ == "__main__":
    unittest.main()
