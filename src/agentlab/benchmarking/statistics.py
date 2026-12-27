"""Small, dependency-free statistical routines with deterministic resampling."""
from __future__ import annotations

import math
import random
from typing import Sequence


def wilson_interval(successes: int, total: int, *, z: float = 1.959963984540054) -> tuple[float, float]:
    if isinstance(successes, bool) or isinstance(total, bool) or not isinstance(successes, int) or not isinstance(total, int):
        raise TypeError("successes and total must be integers")
    if total < 0 or successes < 0 or successes > total:
        raise ValueError("require 0 <= successes <= total")
    if not math.isfinite(z) or z <= 0:
        raise ValueError("z must be finite and positive")
    if total == 0:
        return (0.0, 1.0)
    p = successes / total
    z2 = z * z
    denom = 1 + z2 / total
    center = (p + z2 / (2 * total)) / denom
    margin = z * math.sqrt((p * (1 - p) / total) + z2 / (4 * total * total)) / denom
    lower = 0.0 if successes == 0 else max(0.0, center - margin)
    upper = 1.0 if successes == total else min(1.0, center + margin)
    return (lower, upper)


def percentile(values: Sequence[float], quantile: float) -> float:
    if not values:
        raise ValueError("values cannot be empty")
    if not math.isfinite(quantile) or not 0 <= quantile <= 1:
        raise ValueError("quantile must be between zero and one")
    ordered = sorted(float(value) for value in values)
    if any(not math.isfinite(value) for value in ordered):
        raise ValueError("values must be finite")
    position = (len(ordered) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def bootstrap_mean_interval(
    values: Sequence[float], *, resamples: int = 2000, confidence: float = 0.95, seed: int = 7,
) -> tuple[float, float]:
    if not values:
        raise ValueError("values cannot be empty")
    if isinstance(resamples, bool) or not isinstance(resamples, int) or resamples < 100:
        raise ValueError("resamples must be an integer >= 100")
    if not math.isfinite(confidence) or not 0 < confidence < 1:
        raise ValueError("confidence must be between zero and one")
    sample = [float(value) for value in values]
    if any(not math.isfinite(value) for value in sample):
        raise ValueError("values must be finite")
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        means.append(sum(rng.choice(sample) for _ in sample) / len(sample))
    tail = (1 - confidence) / 2
    return percentile(means, tail), percentile(means, 1 - tail)


def paired_bootstrap_interval(
    left: Sequence[float], right: Sequence[float], *, resamples: int = 2000,
    confidence: float = 0.95, seed: int = 7,
) -> tuple[float, float]:
    if len(left) != len(right) or not left:
        raise ValueError("paired samples must have the same non-zero length")
    deltas = [float(a) - float(b) for a, b in zip(left, right)]
    return bootstrap_mean_interval(deltas, resamples=resamples, confidence=confidence, seed=seed)
