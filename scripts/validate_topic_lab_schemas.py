"""Validate topic scenarios, run events and artifact manifests against JSON Schema.

Requires the optional development dependency: ``python -m pip install -e '.[dev]'``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:  # pragma: no cover - dependency hint exercised by CI install
    raise SystemExit("Install schema validation support with: python -m pip install -e '.[dev]'") from exc


def load_schema(path: Path) -> Draft202012Validator:
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=ROOT / "examples/topic-labs")
    parser.add_argument("--runs", type=Path, default=ROOT / "reports/topic-labs/reference-run")
    parser.add_argument("--output", type=Path, default=None, help="optional JSON report path")
    args = parser.parse_args()

    schemas = {
        "scenario": load_schema(ROOT / "schemas/topic-lab-scenario.schema.json"),
        "event": load_schema(ROOT / "schemas/topic-lab-event.schema.json"),
        "manifest": load_schema(ROOT / "schemas/topic-lab-artifact-manifest.schema.json"),
        "local_agent_descriptor": load_schema(ROOT / "schemas/local-agent-descriptor.schema.json"),
        "local_task_record": load_schema(ROOT / "schemas/local-task-record.schema.json"),
    }
    issues: list[str] = []
    checked = {
        "scenarios": 0, "events": 0, "manifests": 0,
        "local_agent_descriptors": 0, "local_task_records": 0,
    }

    for path in sorted(args.scenarios.glob("[0-9][0-9]-*/scenario.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        errors = sorted(schemas["scenario"].iter_errors(document), key=lambda error: list(error.absolute_path))
        issues.extend(f"{path.relative_to(ROOT)}: {'/'.join(map(str, err.absolute_path))}: {err.message}" for err in errors)
        checked["scenarios"] += 1

    for folder in sorted(path for path in args.runs.iterdir() if path.is_dir()):
        manifest_path = folder / "artifact_manifest.json"
        events_path = folder / "events.jsonl"
        if not manifest_path.is_file() or not events_path.is_file():
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        errors = list(schemas["manifest"].iter_errors(manifest))
        issues.extend(f"{manifest_path.relative_to(ROOT)}: {'/'.join(map(str, err.absolute_path))}: {err.message}" for err in errors)
        checked["manifests"] += 1
        for line_number, raw in enumerate(events_path.read_text(encoding="utf-8").splitlines(), 1):
            if not raw.strip():
                continue
            event = json.loads(raw)
            event_errors = list(schemas["event"].iter_errors(event))
            issues.extend(
                f"{events_path.relative_to(ROOT)}:{line_number}: {'/'.join(map(str, err.absolute_path))}: {err.message}"
                for err in event_errors
            )
            checked["events"] += 1

    a2a_examples = [
        (ROOT / "examples/a2a/local-agent-descriptor.json", "local_agent_descriptor", "local_agent_descriptors"),
        (ROOT / "examples/a2a/local-task-record.json", "local_task_record", "local_task_records"),
    ]
    for path, schema_key, counter in a2a_examples:
        document = json.loads(path.read_text(encoding="utf-8"))
        errors = list(schemas[schema_key].iter_errors(document))
        issues.extend(f"{path.relative_to(ROOT)}: {'/'.join(map(str, err.absolute_path))}: {err.message}" for err in errors)
        checked[counter] += 1

    if checked["scenarios"] != 19:
        issues.append(f"expected 19 scenarios, validated {checked['scenarios']}")
    if checked["manifests"] != 19:
        issues.append(f"expected 19 topic-lab manifests, validated {checked['manifests']}")
    report = {**checked, "issues": issues, "passed": not issues}
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
