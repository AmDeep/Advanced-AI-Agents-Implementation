import unittest

from agentlab.benchmark import BenchmarkCase, BenchmarkRunner, pass_at_k, wilson_interval
from agentlab.learning import ProcessRewardModel, Rollout, ToyGRPOTrainer, run_synthetic_grpo
from agentlab.scaling import adaptive_best_of_n, best_of_n, bounded_beam_search, self_consistency


class BenchmarkLearningTests(unittest.TestCase):
    def test_benchmark_runs_repetitions_and_categories(self):
        suite = BenchmarkRunner([
            BenchmarkCase("1", "alpha", "alpha", "a"),
            BenchmarkCase("2", "beta", "beta", "b"),
        ])
        result = suite.run(lambda text: f"result:{text}", repetitions=3)
        self.assertEqual(result.trials, 6)
        self.assertEqual(result.pass_rate, 1.0)
        self.assertEqual(result.category_rates, {"a": 1.0, "b": 1.0})
        self.assertLessEqual(result.wilson_95[0], 1.0)

    def test_benchmark_captures_system_exceptions(self):
        suite = BenchmarkRunner([BenchmarkCase("1", "x", "ok")])
        result = suite.run(lambda _text: (_ for _ in ()).throw(RuntimeError("failure")))
        self.assertEqual(result.passed, 0)

    def test_wilson_interval_validates_input(self):
        low, high = wilson_interval(5, 10)
        self.assertLess(low, 0.5)
        self.assertGreater(high, 0.5)
        with self.assertRaises(ValueError):
            wilson_interval(11, 10)

    def test_self_consistency_votes_and_respects_compute_budget(self):
        result = self_consistency(
            ["p1", "p2", "p3", "p4"],
            lambda _prompt, index: ["Answer 42", "answer 42", "answer 41", "answer 42"][index],
            lambda answer: 0.9 if "42" in answer else 0.7,
            budget=3,
        )
        self.assertEqual(result.vote_count, 2)
        self.assertAlmostEqual(result.agreement_rate, 2 / 3)
        self.assertEqual(result.total_cost, 3)
        self.assertEqual(result.unspent_budget, 0)

    def test_adaptive_sampling_stops_after_verifier_threshold(self):
        result = adaptive_best_of_n(
            ["weak", "strong", "unused"],
            lambda prompt, _index: prompt,
            lambda answer: 0.99 if answer == "strong" else 0.2,
            budget=3,
            stop_score=0.9,
        )
        self.assertTrue(result.stopped_early)
        self.assertEqual(result.stop_reason, "verifier_threshold_reached")
        self.assertEqual(len(result.result.candidates), 2)
        self.assertEqual(result.result.unspent_budget, 1)

    def test_bounded_beam_search_enforces_node_budget_and_returns_path_metadata(self):
        result = bounded_beam_search(
            "root",
            lambda state, depth: ["verify and test", "guess and skip"] if depth == 1 else ["verified solution", "unsupported result"],
            lambda state: 0.98 if "verified solution" in state else (0.8 if "verify" in state else 0.2),
            budget=4,
            beam_width=2,
            branching_factor=2,
            max_depth=3,
            goal_score=0.95,
        )
        self.assertEqual(result.total_cost, 3)
        self.assertLessEqual(len(result.nodes), 4)
        self.assertGreaterEqual(result.best.verifier_score, 0.95)
        self.assertIsNotNone(result.best.parent_id)

    def test_scaling_strategies_reject_bad_budgets_and_verifier_outputs(self):
        with self.assertRaises(ValueError):
            best_of_n(["x"], lambda _p, _i: "x", lambda _a: float("nan"), budget=1)
        with self.assertRaises(ValueError):
            adaptive_best_of_n(["x"], lambda _p, _i: "x", lambda _a: 1.0, budget=1, min_candidates=2)
        with self.assertRaises(ValueError):
            bounded_beam_search("root", lambda _s, _d: [], lambda _s: 1.0, budget=1)

    def test_pass_at_k_is_validated_and_uses_finite_sample_estimator(self):
        self.assertEqual(pass_at_k(0, 5, 2), 0.0)
        self.assertEqual(pass_at_k(5, 5, 3), 1.0)
        self.assertAlmostEqual(pass_at_k(1, 3, 2), 2 / 3)
        with self.assertRaises(ValueError):
            pass_at_k(True, 3, 2)
        with self.assertRaises(ValueError):
            pass_at_k(2, 3, 4)

    def test_process_reward_model_calibration_returns_confusion_metrics(self):
        prm = ProcessRewardModel()
        result = prm.audit([
            ("verify and test output", True),
            ("guess and skip validation", False),
        ])
        self.assertEqual(result["cases"], 2)
        self.assertEqual(result["accuracy"], 1.0)

    def test_synthetic_grpo_tracks_kl_and_increases_correct_probability(self):
        result = run_synthetic_grpo(steps=8)
        self.assertTrue(result["correct_action_probability_increased"])
        self.assertEqual(len(result["training_log"]), 8)
        self.assertGreaterEqual(result["mean_kl_to_reference"], 0.0)

    def test_grpo_rejects_unknown_action_and_nonfinite_reward(self):
        trainer = ToyGRPOTrainer()
        with self.assertRaises(ValueError):
            trainer.update_group([Rollout("unknown", 1.0, ()), Rollout("correct", 0.0, ())])
        with self.assertRaises(ValueError):
            trainer.update_group([Rollout("correct", float("nan"), ()), Rollout("incorrect", 0.0, ())])

    def test_benchmark_rejects_invalid_case_and_non_string_output(self):
        with self.assertRaises(ValueError):
            BenchmarkCase("case", "input", "  ")
        suite = BenchmarkRunner([BenchmarkCase("case", "input", "expected")])
        result = suite.run(lambda _text: {"not": "text"})  # type: ignore[arg-type]
        self.assertEqual(result.passed, 0)
        self.assertIn("TypeError", result.rows[0]["error"])

    def test_benchmark_validates_repetitions_and_wilson_z(self):
        suite = BenchmarkRunner([BenchmarkCase("case", "input", "expected")])
        with self.assertRaises(ValueError):
            suite.run(lambda text: text, repetitions=True)
        with self.assertRaises(ValueError):
            wilson_interval(1, 2, float("nan"))
        with self.assertRaises(ValueError):
            wilson_interval(True, 2)


if __name__ == "__main__":
    unittest.main()
