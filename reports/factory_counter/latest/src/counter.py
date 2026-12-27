"""Factory-generated integer summary utility."""
from __future__ import annotations

from typing import Iterable


def summarize(values: Iterable[int]) -> dict[str, int | float]:
    """Return count, total, and arithmetic mean for non-empty integer values."""
    numbers = list(values)
    if not numbers:
        raise ValueError("values must contain at least one integer")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in numbers):
        raise TypeError("all values must be integers (booleans are not accepted)")
    total = sum(numbers)
    return {"count": len(numbers), "total": total, "mean": total / len(numbers)}
