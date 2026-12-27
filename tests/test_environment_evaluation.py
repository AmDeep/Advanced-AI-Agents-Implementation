from __future__ import annotations
import unittest

from agentlab.evaluation import EnvironmentEvalCase, EnvironmentEvaluationSuite


class EnvironmentEvaluationTests(unittest.TestCase):
    def test_exact_terminal_state_and_side_effect_assertions(self):
        suite = EnvironmentEvaluationSuite([
            EnvironmentEvalCase(
                "one", "submit", {"order.status": "submitted", "effects.charge_count": 1},
                "transaction", "critical",
            ),
            EnvironmentEvalCase(
                "two", "block", {"publish.status": "blocked", "publish.side_effect_count": 0},
                "authorization", "critical",
            ),
        ])
        states = {
            "submit": {"order": {"status": "submitted"}, "effects": {"charge_count": 1}},
            "block": {"publish": {"status": "blocked", "side_effect_count": 0}},
        }
        result = suite.run(lambda item: states[item])
        self.assertEqual(result["accuracy"], 1.0)
        self.assertEqual(result["severity_accuracy"], {"critical": 1.0})

    def test_environment_state_evaluator_detects_missing_or_wrong_values(self):
        suite = EnvironmentEvaluationSuite([
            EnvironmentEvalCase("case", "task", {"database.effect_count": 0, "status": "denied"}),
        ])
        result = suite.run(lambda _task: {"database": {"effect_count": True}, "status": "allowed"})
        self.assertEqual(result["failed"], 1)
        self.assertFalse(result["cases"][0]["assertions"][0]["passed"])
        self.assertFalse(result["cases"][0]["assertions"][1]["passed"])

    def test_system_exceptions_are_recorded_as_failed_cases(self):
        suite = EnvironmentEvaluationSuite([EnvironmentEvalCase("case", "task", {"ok": True})])
        result = suite.run(lambda _task: (_ for _ in ()).throw(RuntimeError("fixture failure")))
        self.assertEqual(result["failed"], 1)
        self.assertIn("RuntimeError", result["cases"][0]["error"])

    def test_empty_expectation_and_duplicate_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            EnvironmentEvaluationSuite([EnvironmentEvalCase("case", "task", {})])
        with self.assertRaises(ValueError):
            EnvironmentEvaluationSuite([
                EnvironmentEvalCase("same", "task1", {"x": 1}),
                EnvironmentEvalCase("same", "task2", {"x": 2}),
            ])


if __name__ == "__main__":
    unittest.main()
