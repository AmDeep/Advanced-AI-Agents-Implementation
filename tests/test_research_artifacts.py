from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from agentlab.demos import run_demo
from agentlab.grading import MetaGrader, RuleBasedGrader, load_rule_grader_calibration

ROOT = Path(__file__).resolve().parents[1]


class ResearchArtifactTests(unittest.TestCase):
    def test_static_tla_model_contract_is_explicitly_not_tlc(self) -> None:
        completed = subprocess.run(
            [sys.executable, "scripts/check_formal_model_contract.py"],
            cwd=ROOT, text=True, capture_output=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        result = json.loads(completed.stdout)
        self.assertTrue(result["passed"])
        self.assertIn("TLC/model-checker execution is not implied", result["evidence_boundary"])

    def test_grader_calibration_flags_adversarial_negation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "grader-report.json"
            completed = subprocess.run(
                [sys.executable, "scripts/run_grader_calibration.py", "--output", str(output)],
                cwd=ROOT, text=True, capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["case_count"], 9)
            self.assertEqual(result["audit"]["confusion_matrix"]["false_positive"], 3)
            self.assertFalse(result["audit"]["reliable"])
            self.assertEqual(result["deployment_decision"], "reject")

    def test_demo_and_script_share_the_same_nine_case_grader_fixture(self) -> None:
        config, cases = load_rule_grader_calibration()
        self.assertEqual(len(cases), 9)
        grader = RuleBasedGrader(tuple(config["required_terms"]), threshold=config["threshold"])
        audit = MetaGrader(**config["meta_grader_thresholds"]).audit(
            grader, [(case["answer"], case["expected_pass"]) for case in cases],
        )
        self.assertFalse(audit["reliable"])
        self.assertEqual(audit["confusion_matrix"]["false_positive"], 3)
        demo = run_demo("graders")
        self.assertEqual(demo["meta_audit"], audit)
        self.assertEqual(demo["deployment_decision"], "reject")
        repo_dataset = ROOT / "examples/grading/rule-grader-calibration.jsonl"
        self.assertEqual(
            [json.loads(line) for line in repo_dataset.read_text().splitlines()],
            cases,
        )


if __name__ == "__main__":
    unittest.main()
