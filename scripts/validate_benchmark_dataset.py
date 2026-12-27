#!/usr/bin/env python3
"""Validate the checked-in benchmark dataset using the executable domain schema."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agentlab.benchmarking import load_cases  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=ROOT / "examples/benchmarks/architecture-scenarios.jsonl")
    args = parser.parse_args()
    cases = load_cases(args.dataset)
    families = sorted({case.family for case in cases})
    risks = {name: sum(case.risk == name for case in cases) for name in ("low", "medium", "high", "critical")}
    difficulties = {str(level): sum(case.difficulty == level for case in cases) for level in range(1, 6)}
    print({"status": "passed", "cases": len(cases), "families": families, "risk_slices": risks,
           "difficulty_slices": difficulties, "unique_ids": len({case.case_id for case in cases})})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
