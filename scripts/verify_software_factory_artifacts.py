#!/usr/bin/env python3
"""Verify the software factory release bundle and its acceptance evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", nargs="?", type=Path,
                        default=ROOT / "reports/use-cases/software-delivery-factory/v0.12.0-reference")
    args = parser.parse_args()
    from agentlab.software_factory.artifacts import ArtifactManifest

    root = args.bundle.resolve()
    checks: dict[str, bool] = {}
    details: dict[str, object] = {}
    try:
        report = json.loads((root / "release_report.json").read_text(encoding="utf-8"))
        test_report = json.loads((root / "test_report.json").read_text(encoding="utf-8"))
        trace = report["requirement_traceability"]
        checks["factory_status_passed"] = report["status"] == "passed"
        checks["all_release_gates_passed"] = report["failed_gates"] == 0 and report["passed_gates"] == report["gate_count"]
        checks["all_requirements_trace_to_tests"] = trace["mapped_count"] == trace["requirement_count"]
        checks["generated_tests_passed"] = test_report["passed"] is True and test_report["tests_run"] >= 10
        checks["cli_smoke_passed"] = json.loads((root / "cli_smoke.json").read_text(encoding="utf-8"))["passed"] is True
        checks["static_policy_clean"] = json.loads((root / "static_analysis.json").read_text(encoding="utf-8"))["finding_count"] == 0
        checks["generated_package_present"] = all((root / "generated" / relative).is_file() for relative in (
            "src/riskguard/models.py", "src/riskguard/policy.py", "src/riskguard/scoring.py",
            "src/riskguard/service.py", "src/riskguard/cli.py", "tests/test_scoring.py", "tests/test_service.py",
        ))
        manifest = ArtifactManifest.verify(root)
        checks["manifest_valid"] = bool(manifest["passed"])
        details["manifest"] = manifest
        details["gate_count"] = report["gate_count"]
        details["generated_test_count"] = test_report["tests_run"]
        details["requirement_count"] = trace["requirement_count"]
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        checks["bundle_readable"] = False
        details["error"] = f"{type(exc).__name__}: {exc}"
    passed = sum(checks.values())
    summary = {"status": "passed" if passed == len(checks) and checks else "failed",
               "passed": passed, "total": len(checks), "checks": checks, "details": details}
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
