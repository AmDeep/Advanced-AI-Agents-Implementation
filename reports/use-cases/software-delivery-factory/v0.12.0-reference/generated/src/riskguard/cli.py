"""Command-line interface: read a JSON case and print a JSON assessment."""
import argparse
import json
from pathlib import Path
from .service import RiskAssessmentService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assess deterministic operational risk")
    parser.add_argument("input", type=Path, help="JSON file containing case_id and events")
    args = parser.parse_args(argv)
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        assessment = RiskAssessmentService().assess(payload)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(assessment.to_dict(), indent=2, sort_keys=True))
    return 0
