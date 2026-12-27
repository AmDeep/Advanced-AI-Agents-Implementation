"""Reproducible, seeded architecture benchmarks for agent systems.

The built-in simulator is intentionally synthetic. It is useful for comparing
architecture trade-offs and validating benchmark plumbing, not for claiming
real-model performance. Replace ArchitectureSimulator with a live adapter for
provider-backed experiments.
"""
from .models import BenchmarkCase, BenchmarkReport, ArchitectureResult, TrialResult
from .runner import ArchitectureBenchmark, load_cases
from .statistics import wilson_interval, bootstrap_mean_interval

__all__ = [
    "BenchmarkCase", "BenchmarkReport", "ArchitectureResult", "TrialResult",
    "ArchitectureBenchmark", "load_cases", "wilson_interval", "bootstrap_mean_interval",
]
