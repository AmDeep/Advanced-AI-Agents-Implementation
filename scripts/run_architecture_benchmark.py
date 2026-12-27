#!/usr/bin/env python3
"""Run the seeded synthetic architecture benchmark and preserve trial evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agentlab.benchmarking import ArchitectureBenchmark, load_cases  # noqa: E402
from agentlab.benchmarking.reporting import write_report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "examples/benchmarks/architecture-scenarios.jsonl")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports/benchmarks/v0.9.0-reference")
    parser.add_argument("--seeds", default="11,29,47,71,101")
    args = parser.parse_args()
    seeds = tuple(int(part.strip()) for part in args.seeds.split(",") if part.strip())
    report = ArchitectureBenchmark().run(load_cases(args.dataset), seeds=seeds)
    paths = write_report(report, args.output_dir)
    result = {"status": "passed", "case_count": report.case_count, "trial_count": report.trial_count,
              "architectures": [row.to_dict() for row in report.architectures],
              "paired_differences": report.paired_differences, "artifacts": paths}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
