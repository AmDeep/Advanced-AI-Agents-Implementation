"""Run the checked-in labelled calibration set against the lexical demo grader."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from agentlab.grading import MetaGrader, RuleBasedGrader, load_rule_grader_calibration  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=None, help="optional override for the packaged calibration config")
    parser.add_argument("--cases", type=Path, default=None, help="optional override for the packaged JSONL dataset")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/grader-calibration/reference-run.json")
    args = parser.parse_args()

    config, cases = load_rule_grader_calibration(config_path=args.config, dataset_path=args.cases)

    grader = RuleBasedGrader(tuple(config["required_terms"]), threshold=float(config["threshold"]))
    meta = MetaGrader(**config["meta_grader_thresholds"])
    labels = [(case["answer"], case["expected_pass"]) for case in cases]
    audit = meta.audit(grader, labels)
    outcomes = []
    for case in cases:
        grade = grader.grade(case["answer"])
        outcomes.append({
            "case_id": case["case_id"],
            "expected_pass": case["expected_pass"],
            "predicted_pass": grade.passed,
            "correct": grade.passed == case["expected_pass"],
            "score": grade.score,
            "rationale": case.get("rationale", ""),
            "grader_reasons": list(grade.reasons),
        })

    report = {
        "schema_version": "1.0",
        "grader": config["name"],
        "dataset": (
            str(args.cases.relative_to(ROOT)) if args.cases is not None and args.cases.is_relative_to(ROOT)
            else str(args.cases) if args.cases is not None
            else "agentlab/data/rule-grader-calibration.jsonl (packaged resource; mirrored in examples/grading/)"
        ),
        "case_count": len(cases),
        "outcomes": outcomes,
        "audit": audit,
        "deployment_decision": "reject" if not audit["reliable"] else "eligible_for_human_review",
        "interpretation": (
            "Calibration failed. The false-positive example demonstrates why lexical graders must not gate consequential actions."
            if not audit["reliable"] else
            "Calibration thresholds passed on this fixture only; independent human review and out-of-distribution testing are still required."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "audit": audit, "deployment_decision": report["deployment_decision"]}, indent=2))
    # This script succeeded when the audit completed. A rejected grader is the expected fixture outcome.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
