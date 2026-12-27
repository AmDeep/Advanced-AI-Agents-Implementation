from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from agentlab.benchmarking import ArchitectureBenchmark, BenchmarkCase, load_cases, wilson_interval, bootstrap_mean_interval
from agentlab.benchmarking.statistics import paired_bootstrap_interval
from agentlab.benchmarking.reporting import write_report
from agentlab.benchmarking.simulator import ArchitectureSimulator

ROOT = Path(__file__).resolve().parents[1]


class BenchmarkModelsTests(unittest.TestCase):
    def test_invalid_case_is_rejected(self):
        with self.assertRaises(ValueError):
            BenchmarkCase("bad id", "research", 1, ("retrieval",), "low", False, "bad")

    def test_difficulty_bounds_are_enforced(self):
        with self.assertRaises(ValueError):
            BenchmarkCase("case-1", "research", 6, ("retrieval",), "low", False, "bad")

    def test_unknown_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            BenchmarkCase.from_dict({"case_id":"x", "family":"y", "difficulty":1,
                "required_capabilities":["x"], "risk":"low", "requires_approval":False,
                "description":"ok", "surprise":True})

    def test_duplicate_capabilities_are_rejected(self):
        with self.assertRaises(ValueError):
            BenchmarkCase("case-1", "research", 1, ("x", "x"), "low", False, "bad")


class BenchmarkStatisticsTests(unittest.TestCase):
    def test_wilson_interval_edges(self):
        self.assertEqual(wilson_interval(0, 0), (0.0, 1.0))
        low, high = wilson_interval(10, 10)
        self.assertLess(low, 1.0)
        self.assertEqual(high, 1.0)

    def test_wilson_rejects_invalid_counts(self):
        with self.assertRaises(ValueError):
            wilson_interval(11, 10)

    def test_bootstrap_is_seed_reproducible(self):
        first = bootstrap_mean_interval([1, 2, 3, 4], seed=9)
        second = bootstrap_mean_interval([1, 2, 3, 4], seed=9)
        self.assertEqual(first, second)

    def test_bootstrap_rejects_invalid_resample_count(self):
        with self.assertRaises(ValueError):
            bootstrap_mean_interval([1, 2], resamples=10)

    def test_paired_bootstrap_reports_positive_shift(self):
        low, high = paired_bootstrap_interval([0.8, 0.9, 1.0], [0.2, 0.3, 0.4], resamples=1000, seed=4)
        self.assertGreater(low, 0.0)
        self.assertGreater(high, low)

    def test_paired_bootstrap_rejects_unpaired_vectors(self):
        with self.assertRaises(ValueError):
            paired_bootstrap_interval([1, 2], [1])


class BenchmarkRunnerTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases(ROOT / "examples/benchmarks/architecture-scenarios.jsonl")

    def test_dataset_has_60_unique_cases(self):
        self.assertEqual(len(self.cases), 60)
        self.assertEqual(len({case.case_id for case in self.cases}), 60)

    def test_repeated_run_is_deterministic(self):
        benchmark = ArchitectureBenchmark()
        left = benchmark.run(self.cases[:10], seeds=(3, 5))
        right = benchmark.run(self.cases[:10], seeds=(3, 5))
        self.assertEqual([item.to_dict() for item in left.trials], [item.to_dict() for item in right.trials])

    def test_trial_count_and_architecture_counts(self):
        report = ArchitectureBenchmark().run(self.cases, seeds=(1, 2, 3))
        self.assertEqual(report.trial_count, 60 * 3 * 3)
        self.assertEqual(len(report.architectures), 3)
        self.assertTrue(all(item.trial_count == 180 for item in report.architectures))
        self.assertTrue(all(len(item.completion_ci95) == 2 for item in report.architectures))
        self.assertTrue(all(item.completion_ci95[0] <= item.completion_rate <= item.completion_ci95[1]
                            for item in report.architectures))
        self.assertEqual(report.paired_differences["parallel-swarm_vs_single-agent"]["paired_observations"], 60.0)
        self.assertIn("base_token_formula", report.simulation_assumptions)

    def test_safe_architecture_has_approval_gate(self):
        sim = ArchitectureSimulator()
        case = BenchmarkCase("approval-case", "operations", 4,
            ("diagnostics", "risk-review"), "critical", True, "approval-required case")
        profile = next(item for item in sim.profiles if item.name == "hierarchical-verified")
        result = sim.run(case, seed=77, profile=profile)
        self.assertTrue(result.approval_compliant)

    def test_dataset_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cases.jsonl"
            item = self.cases[0].to_dict()
            path.write_text(json.dumps(item) + "\n" + json.dumps(item) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_cases(path)

    def test_report_artifacts_are_written(self):
        report = ArchitectureBenchmark().run(self.cases[:6], seeds=(1,))
        with tempfile.TemporaryDirectory() as temporary:
            output = write_report(report, temporary)
            self.assertEqual(set(output), {"summary", "trials", "metrics", "readme"})
            self.assertTrue((Path(temporary) / "trials.jsonl").is_file())
            self.assertEqual(len((Path(temporary) / "trials.jsonl").read_text().splitlines()), 18)

    def test_benchmark_rejects_duplicate_seeds(self):
        with self.assertRaises(ValueError):
            ArchitectureBenchmark().run(self.cases[:2], seeds=(1, 1))


if __name__ == "__main__":
    unittest.main()
