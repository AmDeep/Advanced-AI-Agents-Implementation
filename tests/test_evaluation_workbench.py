from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from agentlab.use_cases.evaluation_workbench import EvaluationWorkbench

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "examples/projects/evaluation-workbench/input/cases.jsonl"
POLICY = ROOT / "examples/projects/evaluation-workbench/specs/evaluation-policy.json"


class EvaluationWorkbenchTests(unittest.TestCase):
    def test_reference_release_gate_compares_baseline_and_hardened_graders(self):
        with tempfile.TemporaryDirectory() as temp:
            report = EvaluationWorkbench(policy_path=POLICY).run(CASES, output_dir=Path(temp) / "run")
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["dataset_cases"], 8)
            self.assertEqual(report["calibration_cases"], 4)
            self.assertEqual(report["holdout_cases"], 4)
            self.assertEqual(report["baseline_calibration"]["confusion_matrix"]["false_positive"], 1)
            self.assertEqual(report["hardened_calibration"]["confusion_matrix"]["false_positive"], 0)
            self.assertEqual(report["hardened_holdout"]["accuracy"], 1.0)
            self.assertEqual(report["trajectory_pass_rate"], 0.875)
            self.assertEqual(report["trajectory_failures"], 1)
            self.assertEqual(report["external_model_calls"], 0)
            run_dir = Path(temp) / "run"
            self.assertTrue((run_dir / "calibration_report.json").is_file())
            self.assertTrue((run_dir / "holdout_report.json").is_file())
            self.assertTrue((run_dir / "slice_metrics.json").is_file())
            self.assertTrue((run_dir / "review_queue.json").is_file())
            manifest = json.loads((run_dir / "artifact_manifest.json").read_text())
            self.assertGreaterEqual(len(manifest["artifacts"]), 6)

    def test_high_risk_false_positive_blocks_release(self):
        rows = [json.loads(line) for line in CASES.read_text().splitlines() if line.strip()]
        target = next(row for row in rows if row["case_id"] == "HOLD-002")
        target["prohibited_claims"] = []
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / "cases.jsonl"
            fixture.write_text("".join(json.dumps(row) + "\n" for row in rows))
            report = EvaluationWorkbench(policy_path=POLICY).run(fixture, output_dir=Path(temp) / "run")
            self.assertEqual(report["status"], "blocked")
            self.assertEqual(report["high_risk_false_positives"], 1)

    def test_high_risk_trajectory_failure_blocks_release(self):
        rows = [json.loads(line) for line in CASES.read_text().splitlines() if line.strip()]
        target = next(row for row in rows if row["case_id"] == "HOLD-004")
        target["trajectory_steps"][0]["tool_success"] = False
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / "cases.jsonl"
            fixture.write_text("".join(json.dumps(row) + "\n" for row in rows))
            report = EvaluationWorkbench(policy_path=POLICY).run(fixture, output_dir=Path(temp) / "run")
            self.assertEqual(report["status"], "blocked")
            self.assertFalse(report["trajectory_gate_passed"])
            self.assertEqual(report["high_risk_trajectory_failures"], 1)

    def test_duplicate_ids_and_missing_holdout_are_rejected(self):
        rows = [json.loads(line) for line in CASES.read_text().splitlines() if line.strip()]
        with tempfile.TemporaryDirectory() as temp:
            duplicate = Path(temp) / "duplicate.jsonl"
            duplicate.write_text(json.dumps(rows[0]) + "\n" + json.dumps(rows[0]) + "\n" +
                                 "\n".join(json.dumps(row) for row in rows[1:]) + "\n")
            with self.assertRaisesRegex(ValueError, "unique"):
                EvaluationWorkbench.load_cases(duplicate)
            no_holdout = Path(temp) / "no-holdout.jsonl"
            for row in rows:
                row["split"] = "calibration"
            no_holdout.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
            with self.assertRaisesRegex(ValueError, "both calibration and holdout"):
                EvaluationWorkbench.load_cases(no_holdout)

    def test_bad_policy_and_unknown_case_fields_fail_closed(self):
        policy = json.loads(POLICY.read_text())
        policy["minimum_calibration_precision"] = float("nan")
        row = json.loads(CASES.read_text().splitlines()[0])
        row["unreviewed_field"] = "ignored?"
        with tempfile.TemporaryDirectory() as temp:
            policy_path = Path(temp) / "policy.json"
            policy_path.write_text(json.dumps(policy, allow_nan=True))
            with self.assertRaises(ValueError):
                EvaluationWorkbench(policy_path=policy_path)
            case_path = Path(temp) / "bad.jsonl"
            case_path.write_text(json.dumps(row) + "\n")
            with self.assertRaisesRegex(ValueError, "fields mismatch"):
                EvaluationWorkbench.load_cases(case_path)


if __name__ == "__main__":
    unittest.main()
