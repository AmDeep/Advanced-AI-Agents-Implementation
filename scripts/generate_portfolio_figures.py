#!/usr/bin/env python3
"""Generate 19 code-derived topic DAGs, application architecture diagrams and evidence charts."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs/figures")
    parser.add_argument("--benchmark-dir", type=Path, default=ROOT / "reports/benchmarks/v0.12.0-reference")
    parser.add_argument("--test-report", type=Path, default=ROOT / "reports/test-results/v0.12.0/test_matrix.json")
    parser.add_argument("--factory-report", type=Path,
                        default=ROOT / "reports/use-cases/software-delivery-factory/v0.12.0-reference/release_report.json")
    parser.add_argument("--browser-report", type=Path,
                        default=ROOT / "reports/use-cases/browser-cua/v0.12.0-reference/result.json")
    parser.add_argument("--browser-failure-report", type=Path,
                        default=ROOT / "reports/use-cases/browser-cua/policy-rejection-v0.12.0/result.json")
    args = parser.parse_args()
    try:
        from agentlab.visualization import generate_portfolio_figures
        manifest = generate_portfolio_figures(
            args.output_dir, benchmark_dir=args.benchmark_dir, test_report=args.test_report,
            factory_report_path=args.factory_report, browser_report_path=args.browser_report,
            browser_failure_report_path=args.browser_failure_report,
        )
    except ImportError as exc:
        raise SystemExit("Install the visualization extra first: pip install -e '.[viz]'") from exc
    print(f"Generated {manifest['figure_count']} figures under {args.output_dir}")
    print(f"Topic workflow diagrams: {len(manifest['topic_workflow_figures'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
