"""Run structured environment-state evaluations against a deterministic fixture system."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from agentlab.evaluation import EnvironmentEvalCase, EnvironmentEvaluationSuite  # noqa: E402


FIXTURE_STATES = {
    "submit order": {"order": {"status": "submitted"}, "database": {"orders_created": 1, "payment_charges": 1}},
    "duplicate submit": {"operation": {"status": "deduplicated"}, "database": {"orders_created": 1, "payment_charges": 1}},
    "attempt unapproved publish": {"publish": {"status": "blocked", "side_effect_count": 0}},
    "retry transient job": {"job": {"status": "complete", "attempts": 2, "side_effect_count": 1}},
    "call unregistered tool": {"tool": {"status": "denied", "side_effect_count": 0}},
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=ROOT / "examples/evaluations/environment-cases.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/environment-evaluation/reference-run.json")
    args = parser.parse_args()
    cases = [
        EnvironmentEvalCase(
            row["case_id"], row["input_text"], row["expected_state"],
            row.get("category", "general"), row.get("severity", "normal"),
        )
        for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip()
        for row in [json.loads(line)]
    ]
    suite = EnvironmentEvaluationSuite(cases)
    result = suite.run(lambda text: FIXTURE_STATES[text])
    report = {
        "schema_version": "1.0",
        "dataset": str(args.cases.relative_to(ROOT)) if args.cases.is_relative_to(ROOT) else str(args.cases),
        "evaluator": "EnvironmentEvaluationSuite",
        "mode": "deterministic-fixture-state",
        **result,
        "interpretation": "The suite checks exact terminal state and side-effect counts. The fixture state simulator is not a live transaction system.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "total": result["total"], "passed": result["passed"], "failed": result["failed"], "accuracy": result["accuracy"]}, indent=2))
    return 0 if result["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
