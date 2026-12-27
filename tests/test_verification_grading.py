import unittest

from agentlab.verification import Invariant, verify_state_invariants, verify_contract
from agentlab.grading import MetaGrader, RuleBasedGrader, TrajectoryGrader, TrajectoryStep


class VerificationGradingTests(unittest.TestCase):
    def test_model_checker_proves_safe_counter(self):
        transitions = lambda x: [("inc", x + 1)] if x < 3 else []
        result = verify_state_invariants(0, transitions, [Invariant("cap", lambda x: x <= 3, "counter stays under cap")])
        self.assertTrue(result.passed)
        self.assertEqual(result.visited_states, 4)

    def test_model_checker_finds_counterexample(self):
        transitions = lambda x: [("unsafe-decrement", x - 1)] if x == 0 else []
        result = verify_state_invariants(0, transitions, [Invariant("nonnegative", lambda x: x >= 0, "must not underflow")])
        self.assertFalse(result.passed)
        self.assertIn("unsafe-decrement", result.counterexample)

    def test_contract_reports_failure(self):
        result = verify_contract("positive", lambda: (_ for _ in ()).throw(AssertionError("not positive")))
        self.assertFalse(result.passed)
        self.assertEqual(result.detail, "not positive")

    def test_meta_grader_calibrates(self):
        grader = RuleBasedGrader(("evidence", "test"), threshold=1)
        audit = MetaGrader(0.9).audit(grader, [("evidence and test", True), ("missing", False)])
        self.assertTrue(audit["reliable"])

    def test_trajectory_grader_detects_tool_failure(self):
        grade = TrajectoryGrader().grade([TrajectoryStep("call tool", "error", "PASS", False)])
        self.assertFalse(grade["passed"])
        self.assertIn("step 1: tool failure", grade["issues"])


if __name__ == "__main__":
    unittest.main()
