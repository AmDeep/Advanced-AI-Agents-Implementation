"""Run the offline verification matrix and write a machine-readable result report."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(name: str, command: list[str]) -> dict[str, object]:
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    text_output = (completed.stdout + completed.stderr).strip()
    return {
        "name": name,
        "command": " ".join(command),
        "returncode": completed.returncode,
        "passed": completed.returncode == 0,
        "output_tail": text_output[-6000:],
    }


def main() -> int:
    results = [
        run("compile", [sys.executable, "-m", "compileall", "-q", "src", "tests", "examples", "scripts"]),
        run("unit-and-integration-tests", [sys.executable, "-W", "error::ResourceWarning", "-m", "unittest", "discover", "-s", "tests", "-v"]),
        run("all-offline-demos", [sys.executable, "-m", "agentlab", "demo", "all", "--output", "reports/validation_demo_results.json"]),
        run("a2a_task_lifecycle_regression", [sys.executable, "-m", "unittest", "tests.test_a2a_lifecycle", "-v"]),
        run("a2a-discovery-task-artifact-demo", [sys.executable, "-m", "agentlab", "demo", "a2a", "--output", "reports/a2a/reference-demo.json"]),
        run("invoice-end-to-end", [sys.executable, "-m", "agentlab", "workflow", "invoice-quality", "--input", "examples/projects/invoice-quality/input/invoices.csv", "--brief", "examples/projects/invoice-quality/specs/brief.json", "--output-dir", "reports/end_to_end/validation_run"]),
        run("software-factory-example", [sys.executable, "examples/run_factory_project.py"]),
        run("trajectory-positive-negative-fixtures", [sys.executable, "scripts/verify_trajectory_fixtures.py"]),
        run("all-19-topic-labs", [sys.executable, "-m", "agentlab", "topic-lab", "all", "--output-dir", "reports/topic-labs/validation-run"]),
        run("topic-lab-evidence-integrity", [sys.executable, "scripts/verify_topic_lab_artifacts.py", "reports/topic-labs/validation-run"]),
        run("grader-adversarial-calibration", [sys.executable, "scripts/run_grader_calibration.py", "--output", "reports/grader-calibration/validation-run.json"]),
        run("structured-environment-evaluations", [sys.executable, "scripts/run_environment_evaluation.py", "--output", "reports/environment-evaluation/validation-run.json"]),
        run("formal-model-static-contract", [sys.executable, "scripts/check_formal_model_contract.py"]),
        run("topic-lab-json-schema-validation", [sys.executable, "scripts/validate_topic_lab_schemas.py", "--runs", "reports/topic-labs/validation-run", "--output", "reports/schema-validation/validation-run.json"]),
        run("documentation-and-fixture-contracts", [sys.executable, "scripts/check_repository_contracts.py"]),
        run("reference-artifact-integrity", [sys.executable, "scripts/verify_artifacts.py", "reports/end_to_end/reference_run"]),
        run("credential-scan", [sys.executable, "scripts/check_secrets.py"]),
    ]
    payload = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version,
        "evidence_label": "local deterministic reference validation; no live provider calls",
        "checks": results,
        "passed": sum(bool(item["passed"]) for item in results),
        "failed": sum(not bool(item["passed"]) for item in results),
    }
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "validation_report.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = [
        "# Validation Report",
        "",
        f"Generated: {payload['generated_at']}",
        "",
        f"**Passed: {payload['passed']} / {len(results)} checks**",
        "",
        "Evidence: local deterministic reference validation; no live provider calls.",
        "",
        "| Check | Result | Command |",
        "|---|---|---|",
    ]
    summary.extend(f"| {item['name']} | {'PASS' if item['passed'] else 'FAIL'} | `{item['command']}` |" for item in results)
    for item in results:
        if not item["passed"]:
            summary += ["", f"## Failure: {item['name']}", "", "```text", str(item["output_tail"]), "```"]
    (reports / "VALIDATION.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(json.dumps({"passed": payload["passed"], "failed": payload["failed"], "report": str(reports / "validation_report.json")}, indent=2))
    return 0 if payload["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
