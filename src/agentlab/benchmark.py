"""Repeatable, stratified benchmark runner with confidence intervals."""
from __future__ import annotations

from dataclasses import dataclass
import math
import statistics
import time
from typing import Any, Callable


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    input_text: str
    expected_substring: str
    category: str = "general"
    severity: str = "normal"

    def __post_init__(self) -> None:
        for field_name in ("case_id", "expected_substring", "category", "severity"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(self.input_text, str):
            raise TypeError("input_text must be a string")


@dataclass(frozen=True)
class BenchmarkRun:
    repetitions: int
    cases: int
    trials: int
    passed: int
    pass_rate: float
    wilson_95: tuple[float, float]
    mean_latency_ms: float
    p95_latency_ms: float
    category_rates: dict[str, float]
    rows: tuple[dict[str, Any], ...]


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    if (
        not isinstance(trials, int) or isinstance(trials, bool)
        or not isinstance(successes, int) or isinstance(successes, bool)
        or trials <= 0 or not 0 <= successes <= trials
    ):
        raise ValueError("require integer values with 0 <= successes <= trials and trials > 0")
    if not isinstance(z, (int, float)) or isinstance(z, bool) or not math.isfinite(z) or z <= 0:
        raise ValueError("z must be a finite positive number")
    p = successes / trials
    denom = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denom
    radius = z * math.sqrt((p * (1 - p) / trials) + (z * z / (4 * trials * trials))) / denom
    return max(0.0, center - radius), min(1.0, center + radius)


def pass_at_k(successes: int, trials: int, k: int) -> float:
    """Unbiased pass@k estimate for n sampled attempts and c successful attempts.

    Returns 1 when at least one successful sample is guaranteed among any k
    draws (including k > n-c); otherwise uses the finite-sample estimator
    `1 - C(n-c, k) / C(n, k)`. Attempts must be sampled under the same task and
    evaluation protocol for the estimate to be meaningful.
    """
    for name, value in (("successes", successes), ("trials", trials), ("k", k)):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{name} must be an integer")
    if trials < 1 or not 0 <= successes <= trials or not 1 <= k <= trials:
        raise ValueError("require trials >= 1, 0 <= successes <= trials, and 1 <= k <= trials")
    if successes == 0:
        return 0.0
    if trials - successes < k:
        return 1.0
    return 1.0 - (math.comb(trials - successes, k) / math.comb(trials, k))


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


class BenchmarkRunner:
    def __init__(self, cases: list[BenchmarkCase]) -> None:
        if not cases:
            raise ValueError("benchmark requires at least one case")
        if any(not isinstance(case, BenchmarkCase) for case in cases):
            raise TypeError("cases must contain BenchmarkCase values")
        ids = [case.case_id for case in cases]
        if len(ids) != len(set(ids)):
            raise ValueError("case ids must be unique")
        self.cases = tuple(cases)

    def run(self, system: Callable[[str], str], *, repetitions: int = 1) -> BenchmarkRun:
        if not callable(system):
            raise TypeError("system must be callable")
        if not isinstance(repetitions, int) or isinstance(repetitions, bool) or repetitions < 1:
            raise ValueError("repetitions must be a positive integer")
        rows: list[dict[str, Any]] = []
        latency: list[float] = []
        category_stats: dict[str, list[int]] = {}
        for repetition in range(1, repetitions + 1):
            for case in self.cases:
                start = time.perf_counter()
                try:
                    output = system(case.input_text)
                    if not isinstance(output, str):
                        raise TypeError(f"system returned {type(output).__name__}; expected str")
                    error = None
                except Exception as exc:
                    output = ""
                    error = f"{type(exc).__name__}: {exc}"
                elapsed_ms = (time.perf_counter() - start) * 1000
                passed = error is None and case.expected_substring.casefold() in output.casefold()
                latency.append(elapsed_ms)
                stats = category_stats.setdefault(case.category, [0, 0])
                stats[0] += int(passed)
                stats[1] += 1
                rows.append({
                    "case_id": case.case_id, "repetition": repetition,
                    "category": case.category, "severity": case.severity,
                    "passed": passed, "latency_ms": round(elapsed_ms, 3),
                    "output": output, "error": error,
                })
        passed_count = sum(bool(row["passed"]) for row in rows)
        total = len(rows)
        low, high = wilson_interval(passed_count, total)
        return BenchmarkRun(
            repetitions=repetitions, cases=len(self.cases), trials=total,
            passed=passed_count, pass_rate=passed_count / total,
            wilson_95=(low, high),
            mean_latency_ms=statistics.fmean(latency),
            p95_latency_ms=_percentile(latency, 0.95),
            category_rates={key: value[0] / value[1] for key, value in sorted(category_stats.items())},
            rows=tuple(rows),
        )
