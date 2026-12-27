"""Validate shipped application policies against JSON Schemas and runtime parsers."""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        print("Install dev extras to validate schemas: pip install -e '.[dev]'", file=sys.stderr)
        return 2

    specifications = [
        ("schemas/support-policy.schema.json", "examples/projects/support-desk/specs/policy.json"),
        ("schemas/incident-approval-policy.schema.json", "examples/projects/incident-operations/specs/approval-policy.json"),
        ("schemas/evaluation-policy.schema.json", "examples/projects/evaluation-workbench/specs/evaluation-policy.json"),
    ]
    issues = []
    for schema_rel, instance_rel in specifications:
        schema = json.loads((ROOT / schema_rel).read_text(encoding="utf-8"))
        instance = json.loads((ROOT / instance_rel).read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.path))
        for error in errors:
            issues.append(f"{instance_rel}: {'/'.join(map(str, error.path))}: {error.message}")

    sys.path.insert(0, str(ROOT / "src"))
    from agentlab.use_cases.support_desk import SupportPolicy
    from agentlab.use_cases.incident_operations import IncidentPolicy
    SupportPolicy.from_file(ROOT / specifications[0][1])
    IncidentPolicy.from_file(ROOT / specifications[1][1])
    from agentlab.use_cases.evaluation_workbench import EvaluationPolicy, EvaluationCase
    EvaluationPolicy.from_file(ROOT / specifications[2][1])
    case_schema = json.loads((ROOT / "schemas/evaluation-case.schema.json").read_text())
    case_validator = Draft202012Validator(case_schema)
    case_fixture = ROOT / "examples/projects/evaluation-workbench/input/cases.jsonl"
    for line_number, line in enumerate(case_fixture.read_text().splitlines(), 1):
        if line.strip():
            case = json.loads(line)
            errors = sorted(case_validator.iter_errors(case), key=lambda error: list(error.path))
            issues.extend(f"{case_fixture.relative_to(ROOT)}:{line_number}: {error.message}" for error in errors)
            EvaluationCase.from_dict(case)
    report = {"schemas_checked": len(specifications) + 1, "runtime_policies_loaded": len(specifications),
              "issues": issues, "passed": not issues}
    print(json.dumps(report, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
