#!/usr/bin/env python3
"""Run the complete offline v0.12 release verification and evidence build.

The release gate rebuilds reference outputs, executes tests and project workflows,
validates both browser-CUA success and rejection paths, builds/installs a wheel,
and regenerates the visual gallery. External APIs, model training, hosted browser
sessions, Docker runtime and TLC model checking are deliberately not implied.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "0.12.0"


def run_gate(name: str, command: list[str], *, cwd: Path = ROOT,
             env: dict[str, str] | None = None, log_dir: Path) -> dict[str, Any]:
    started = time.perf_counter()
    print(f"[release] START {name}", flush=True)
    try:
        completed = subprocess.run(command, cwd=cwd, env=env, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=180)
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        completed = subprocess.CompletedProcess(command, 124, output + "\nGATE TIMEOUT after 180 seconds\n")
    duration_ms = round((time.perf_counter() - started) * 1000, 3)
    log_path = log_dir / f"{name}.log"
    log_path.write_text(completed.stdout, encoding="utf-8")
    result = {
        "name": name,
        "command": command,
        "returncode": completed.returncode,
        "passed": completed.returncode == 0,
        "duration_ms": duration_ms,
        "log": log_path.relative_to(log_dir.parent).as_posix(),
        "output_tail": completed.stdout[-3500:],
    }
    (log_dir / f"{name}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    state = "PASS" if result["passed"] else "FAIL"
    print(f"[release] {state} {name} ({duration_ms:.1f} ms)", flush=True)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(f"reports/release-validation/v{RELEASE}"))
    parser.add_argument("--skip-wheel", action="store_true", help="skip local wheel build/install smoke test")
    args = parser.parse_args()
    output_root = args.output_root if args.output_root.is_absolute() else ROOT / args.output_root
    output_root = output_root.resolve()
    if output_root.exists() and any(output_root.iterdir()):
        raise SystemExit(f"release output directory must be empty: {output_root}")
    log_dir = output_root / "gates"
    log_dir.mkdir(parents=True, exist_ok=True)

    # Stage the report referenced by documentation before the repository link checker runs.
    (output_root / "VALIDATION.md").write_text(
        f"# Release validation v{RELEASE}\n\nValidation report is being generated.\n", encoding="utf-8")

    gates: list[dict[str, Any]] = []
    py = sys.executable
    base_env = dict(os.environ)
    old_pythonpath = base_env.get("PYTHONPATH", "")
    base_env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + old_pythonpath if old_pythonpath else "")

    def gate(name: str, command: list[str], *, env: dict[str, str] | None = None) -> None:
        gates.append(run_gate(name, command, env=env or base_env, log_dir=log_dir))

    # Source, contract and project execution.
    gate("compileall", [py, "-m", "compileall", "-q", "src", "tests", "examples", "scripts"])
    gate("full-unit-and-integration-test-matrix", [py, "scripts/run_test_matrix.py"])
    gate("all-offline-demos", [py, "-m", "agentlab", "demo", "all", "--output", str(output_root / "demos.json")])

    topic_projects = output_root / "topic-projects"
    gate("nineteen-independent-topic-projects", [py, "-m", "agentlab", "project-lab", "all", "--output-dir", str(topic_projects)])
    gate("topic-project-artifact-integrity", [py, "scripts/verify_topic_project_artifacts.py", str(topic_projects)])

    topic_labs = output_root / "topic-labs"
    gate("nineteen-topic-labs", [py, "-m", "agentlab", "topic-lab", "all", "--output-dir", str(topic_labs)])
    gate("topic-lab-artifact-integrity", [py, "scripts/verify_topic_lab_artifacts.py", str(topic_labs)])
    gate("topic-lab-json-schema-validation", [py, "scripts/validate_topic_lab_schemas.py", "--runs", str(topic_labs),
         "--output", str(output_root / "topic-lab-schema-validation.json")])

    # Vertical applications and full reference projects.
    gate("support-desk-application", [py, "-m", "agentlab", "use-case", "support-desk",
         "--tickets", "examples/projects/support-desk/input/tickets.jsonl",
         "--knowledge-dir", "examples/projects/support-desk/kb",
         "--policy", "examples/projects/support-desk/specs/policy.json",
         "--output-dir", str(output_root / "support-desk")])
    gate("incident-operations-application", [py, "-m", "agentlab", "use-case", "incident-operations",
         "--incidents", "examples/projects/incident-operations/input/incidents.jsonl",
         "--approval-policy", "examples/projects/incident-operations/specs/approval-policy.json",
         "--output-dir", str(output_root / "incident-operations")])
    gate("evaluation-workbench-application", [py, "-m", "agentlab", "use-case", "evaluation-workbench",
         "--evaluation-cases", "examples/projects/evaluation-workbench/input/cases.jsonl",
         "--evaluation-policy", "examples/projects/evaluation-workbench/specs/evaluation-policy.json",
         "--output-dir", str(output_root / "evaluation-workbench")])
    factory_dir = ROOT / "reports/use-cases/software-delivery-factory" / f"v{RELEASE}-reference"
    if factory_dir.exists():
        shutil.rmtree(factory_dir)
    gate("software-delivery-factory", [py, "-m", "agentlab", "use-case", "software-delivery-factory",
         "--release-brief", "examples/projects/software-delivery-factory/specs/brief.json",
         "--output-dir", str(factory_dir)])
    gate("software-factory-independent-evidence-verifier", [py, "scripts/verify_software_factory_artifacts.py", str(factory_dir)])

    # Real Chromium browser reference: positive and expected-denial scenarios.
    browser_executable = shutil.which("chromium") or shutil.which("google-chrome")
    if browser_executable:
        gate("browser-cua-positive-and-negative-reference-runs", [py, "scripts/run_browser_cua_reference.py",
             "--executable", browser_executable, "--replace"])
        gate("browser-cua-evidence-verification", [py, "scripts/verify_browser_cua_artifacts.py"])
    else:
        gates.append({"name": "browser-cua-positive-and-negative-reference-runs", "passed": True,
                      "skipped": True, "reason": "Chromium binary unavailable; browser integration tests remain optional."})
        gates.append({"name": "browser-cua-evidence-verification", "passed": True, "skipped": True,
                      "reason": "Skipped with Chromium runtime gate."})

    gate("telemetry-sinks", [py, "examples/telemetry/telemetry_sink_demo.py",
         "--output-dir", str(output_root / "telemetry")])
    gate("invoice-quality-end-to-end", [py, "-m", "agentlab", "workflow", "invoice-quality",
         "--input", "examples/projects/invoice-quality/input/invoices.csv",
         "--brief", "examples/projects/invoice-quality/specs/brief.json",
         "--output-dir", str(output_root / "invoice-quality")])
    benchmark_dir = ROOT / "reports/benchmarks" / f"v{RELEASE}-reference"
    if benchmark_dir.exists():
        shutil.rmtree(benchmark_dir)
    gate("architecture-benchmark", [py, "-m", "agentlab", "benchmark-architectures",
         "--dataset", "examples/benchmarks/architecture-scenarios.jsonl",
         "--output-dir", str(benchmark_dir),
         "--seeds", "11,29,47,71,101"])

    # Schemas, formal artefacts, trajectories, runtime/security contracts.
    gate("application-policy-schema-validation", [py, "scripts/validate_policy_schemas.py"])
    gate("browser-task-and-policy-schema-validation", [py, "scripts/validate_browser_cua_schemas.py"])
    gate("formal-model-artifact-contract", [py, "scripts/check_formal_model_contract.py"])
    gate("trajectory-positive-negative-fixtures", [py, "scripts/verify_trajectory_fixtures.py"])
    gate("container-deployment-contract", [py, "scripts/check_deployment_contracts.py"])
    gate("credential-and-secret-scan", [py, "scripts/check_secrets.py"])
    gate("portable-generated-artifacts", [py, "scripts/check_portable_artifacts.py"])

    # Generate visual outputs from the actual workflows and reports.
    gate("architecture-workflow-and-results-figures", [py, "scripts/generate_portfolio_figures.py",
         "--benchmark-dir", str(benchmark_dir),
         "--test-report", str(ROOT / "reports/test-results" / f"v{RELEASE}" / "test_matrix.json"),
         "--factory-report", str(factory_dir / "release_report.json"),
         "--browser-report", str(ROOT / "reports/use-cases/browser-cua" / f"v{RELEASE}-reference" / "result.json"),
         "--browser-failure-report", str(ROOT / "reports/use-cases/browser-cua" / f"policy-rejection-v{RELEASE}" / "result.json")])

    # Local wheel build and isolated import/CLI smoke test.
    if not args.skip_wheel:
        with tempfile.TemporaryDirectory(prefix="agentlab-release-") as temporary:
            temp = Path(temporary)
            wheel_dir, install_dir, smoke_dir = temp / "wheels", temp / "install", temp / "smoke"
            wheel_dir.mkdir(); install_dir.mkdir(); smoke_dir.mkdir()
            gates.append(run_gate("wheel-build", [py, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation",
                 "--wheel-dir", str(wheel_dir), str(ROOT)], log_dir=log_dir))
            wheel_paths = list(wheel_dir.glob("*.whl"))
            if len(wheel_paths) == 1:
                gates.append(run_gate("wheel-install-isolated", [py, "-m", "pip", "install", "--no-deps", "--target",
                     str(install_dir), str(wheel_paths[0])], log_dir=log_dir))
                smoke_env = dict(base_env)
                smoke_env["PYTHONPATH"] = str(install_dir)
                gates.append(run_gate("wheel-import-cli-and-version-smoke", [py, "-c",
                     "import agentlab; from agentlab.browser_cua import BrowserActionPolicy; "
                     "from agentlab.software_factory import SoftwareDeliveryFactory; "
                     "assert agentlab.__version__ == '0.12.0'; print('isolated wheel imports passed')"],
                     cwd=smoke_dir, env=smoke_env, log_dir=log_dir))
            else:
                gates.append({"name": "wheel-build-output-contract", "passed": False,
                              "reason": f"Expected one wheel, found {len(wheel_paths)}."})
    else:
        gates.append({"name": "wheel-build-and-install", "passed": True, "skipped": True,
                      "reason": "Skipped by --skip-wheel."})

    # Repository contracts run last, after the gallery and all report files exist.
    gates.append(run_gate("documentation-schema-and-fixture-contracts", [py, "scripts/check_repository_contracts.py"],
                          env=base_env, log_dir=log_dir))

    passed = sum(bool(item.get("passed")) for item in gates)
    failed = len(gates) - passed
    skipped = sum(bool(item.get("skipped")) for item in gates)
    payload = {
        "release": RELEASE,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "platform": sys.platform,
        "evidence_boundary": "Local deterministic validation. Browser CUA uses local synthetic HTML and Chromium. No live Groq/provider calls, GPU training, hosted browser, Docker runtime, hardened VM isolation, distributed worker cluster or TLC model-checking result is implied.",
        "gate_count": len(gates), "passed": passed, "failed": failed, "skipped": skipped,
        "checks": gates, "status": "passed" if failed == 0 else "failed",
    }
    (output_root / "validation_report.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    rows = [f"# Release validation v{RELEASE}", "", f"Generated: {payload['generated_at']}", "",
            f"**{passed}/{len(gates)} gates passed · {failed} failed · {skipped} skipped**", "",
            payload["evidence_boundary"], "", "| Gate | Result | Duration (ms) |", "|---|---:|---:|"]
    rows.extend(f"| {item['name']} | {'SKIP' if item.get('skipped') else 'PASS' if item.get('passed') else 'FAIL'} | {item.get('duration_ms', '—')} |"
                for item in gates)
    (output_root / "VALIDATION.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(json.dumps({"status": payload["status"], "passed": passed, "failed": failed,
                      "skipped": skipped, "report": str(output_root / "validation_report.json")}, indent=2))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
