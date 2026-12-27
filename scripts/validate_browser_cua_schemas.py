#!/usr/bin/env python3
"""Validate checked-in browser task and policy fixtures against JSON Schemas."""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        print(json.dumps({"status": "unavailable", "reason": str(exc)}))
        return 2
    pairs = [
        ("schemas/browser-task.schema.json", "examples/projects/browser-cua/specs/task.json"),
        ("schemas/browser-task.schema.json", "examples/projects/browser-cua/specs/policy-rejection-task.json"),
        ("schemas/browser-cua-policy.schema.json", "examples/projects/browser-cua/specs/policy.json"),
    ]
    results = []
    for schema_name, fixture_name in pairs:
        schema = json.loads((ROOT / schema_name).read_text(encoding="utf-8"))
        fixture = json.loads((ROOT / fixture_name).read_text(encoding="utf-8"))
        errors = sorted(Draft202012Validator(schema).iter_errors(fixture), key=lambda item: list(item.path))
        results.append({"schema": schema_name, "fixture": fixture_name,
                        "passed": not errors, "errors": [item.message for item in errors]})
    passed = sum(item["passed"] for item in results)
    report = {"status": "passed" if passed == len(results) else "failed",
              "passed": passed, "total": len(results), "checks": results}
    print(json.dumps(report, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
