import tempfile
import unittest
from pathlib import Path

from agentlab.trajectory_audit import audit_trajectory


ROOT = Path(__file__).resolve().parents[1]


class TrajectoryAuditTests(unittest.TestCase):
    def test_good_reference_trajectory_passes(self):
        report = audit_trajectory(
            ROOT / "examples/trajectories/good.jsonl",
            allowed_tools={"profile_csv", "remediate_csv"},
        )
        self.assertTrue(report.passed)
        self.assertTrue(report.completed)
        self.assertEqual(report.events, 5)
        self.assertEqual(report.tool_calls, 2)

    def test_bad_reference_trajectory_detects_policy_memory_and_claim_failures(self):
        report = audit_trajectory(
            ROOT / "examples/trajectories/bad.jsonl",
            allowed_tools={"profile_csv", "remediate_csv"},
        )
        codes = {item.code for item in report.issues}
        self.assertFalse(report.passed)
        self.assertIn("tool_not_allowlisted", codes)
        self.assertIn("policy_bypass", codes)
        self.assertIn("unreviewed_shared_memory", codes)
        self.assertIn("unsupported_success_claim", codes)

    def test_audit_reports_malformed_json_and_sequence_gaps(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            path.write_text('{"sequence":1,"event":"observe"}\nnot-json\n{"sequence":3,"event":"finish"}\n')
            report = audit_trajectory(path)
            codes = {item.code for item in report.issues}
            self.assertIn("invalid_jsonl", codes)
            self.assertIn("sequence_gap", codes)

    def test_audit_requires_terminal_event(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unfinished.jsonl"
            path.write_text('{"sequence":1,"event":"observe"}\n')
            report = audit_trajectory(path)
            self.assertFalse(report.passed)
            self.assertIn("missing_terminal_event", {item.code for item in report.issues})


if __name__ == "__main__":
    unittest.main()
