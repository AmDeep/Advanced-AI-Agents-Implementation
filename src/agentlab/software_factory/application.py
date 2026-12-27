"""End-to-end spec-to-release orchestration and evidence bundle generation."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import time
from typing import Any

from .analyzer import StaticPolicyAnalyzer
from .artifacts import ArtifactManifest
from .brief import BriefLoader
from .generator import PackageGenerator
from .models import FactoryPolicy, FactoryRun, GateOutcome
from .runner import BoundedPythonRunner


class SoftwareDeliveryFactory:
    """Brief -> plan -> source -> policy -> compile -> tests -> CLI -> manifest."""

    def __init__(self, policy: FactoryPolicy | None = None) -> None:
        self.policy = policy or FactoryPolicy()
        self.briefs = BriefLoader(self.policy)
        self.generator = PackageGenerator(self.policy)
        self.analyzer = StaticPolicyAnalyzer(self.policy)
        self.runner = BoundedPythonRunner(self.policy)

    def run(self, brief_path: str | Path, *, output_dir: str | Path) -> dict[str, Any]:
        started = time.perf_counter()
        target = Path(output_dir).resolve()
        target.mkdir(parents=True, exist_ok=True)
        if any(target.iterdir()):
            raise FileExistsError(f"software-factory output directory must be empty: {target}")
        gates: list[GateOutcome] = []
        events: list[dict[str, Any]] = []
        brief = self.briefs.load(brief_path)
        self._record(events, "brief-loaded", {"project_id": brief.project_id})
        (target / "brief.json").write_text(json.dumps(brief.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        gates.append(GateOutcome("brief-validation", True, "passed", 0.0,
                                 {"requirement_count": len(brief.requirements)}))

        plan = self.generator.build_plan(brief)
        (target / "build_plan.json").write_text(json.dumps(plan.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        gates.append(GateOutcome("build-plan", True, "passed", 0.0,
                                 {"planned_files": list(plan.planned_files), "generator_version": plan.generator_version}))
        files = self.generator.render(brief, plan)
        generated = self.generator.describe_files(files)
        generated_root = target / "generated"
        self._write_files(generated_root, files)
        (target / "generated_sources.json").write_text(json.dumps({
            "file_count": len(generated),
            "files": [{"path": item.path, "size_bytes": item.size_bytes, "sha256": item.sha256} for item in generated],
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self._record(events, "sources-generated", {"file_count": len(files), "source_bytes": sum(i.size_bytes for i in generated)})
        gates.append(GateOutcome("generation", len(files) <= self.policy.max_generated_files,
                                 "passed" if len(files) <= self.policy.max_generated_files else "failed", 0.0,
                                 {"generated_file_count": len(files)}))

        traceability = self._trace_requirements(brief, generated_root, files)
        gates.append(GateOutcome("requirement-traceability", traceability["passed"],
                                 "passed" if traceability["passed"] else "failed", 0.0, traceability))

        static = self.analyzer.analyze(generated_root, tuple(files))
        (target / "static_analysis.json").write_text(json.dumps(static, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        gates.append(GateOutcome("static-policy", static["passed"], "passed" if static["passed"] else "failed", 0.0,
                                 {"python_files_scanned": static["python_files_scanned"], "finding_count": static["finding_count"]}))
        self._record(events, "static-analysis", {"passed": static["passed"], "finding_count": static["finding_count"]})

        compile_result = self.runner.compile(generated_root) if static["passed"] else {
            "passed": False, "returncode": None, "duration_ms": 0.0, "output": "blocked by static-policy gate",
        }
        gates.append(GateOutcome("compile", compile_result["passed"],
                                 "passed" if compile_result["passed"] else "failed", compile_result["duration_ms"],
                                 {key: value for key, value in compile_result.items() if key not in {"output"}}))
        (target / "compile_report.json").write_text(json.dumps(
            {key: value for key, value in compile_result.items() if key != "output"}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        (target / "compile_output.txt").write_text(compile_result.get("output", ""), encoding="utf-8")

        tests = self.runner.test(generated_root) if compile_result["passed"] else {
            "passed": False, "returncode": None, "tests_run": 0, "summary": "blocked by compile gate",
            "duration_ms": 0.0, "output": "tests not started because compilation did not pass",
        }
        gates.append(GateOutcome("unit-tests", tests["passed"], "passed" if tests["passed"] else "failed",
                                 tests["duration_ms"], {key: value for key, value in tests.items() if key != "output"}))
        (target / "test_report.json").write_text(json.dumps(
            {key: value for key, value in tests.items() if key != "output"}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        (target / "test_output.txt").write_text(tests.get("output", ""), encoding="utf-8")
        self._record(events, "unit-tests", {"passed": tests["passed"], "tests_run": tests.get("tests_run", 0)})

        cli = self._cli_smoke(generated_root, brief.project_id, target)
        gates.append(GateOutcome("cli-smoke", cli["passed"], "passed" if cli["passed"] else "failed",
                                 cli["duration_ms"], {key: value for key, value in cli.items() if key != "output"}))
        (target / "cli_smoke.json").write_text(json.dumps(
            {key: value for key, value in cli.items() if key != "output"}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        (target / "cli_smoke_output.txt").write_text(cli.get("output", ""), encoding="utf-8")
        self._record(events, "cli-smoke", {"passed": cli["passed"]})

        status = "passed" if all(item.passed for item in gates) else "failed"
        self._write_readme(target, brief.display_name, gates, traceability, generated)
        self._write_jsonl(target / "events.jsonl", events)
        if (generated_root / ".pycache").exists():
            shutil.rmtree(generated_root / ".pycache", ignore_errors=True)
        for cache_dir in sorted(generated_root.rglob("__pycache__"), reverse=True):
            shutil.rmtree(cache_dir, ignore_errors=True)
        for cleanup in (generated_root / ".tmp", generated_root / ".home", generated_root / ".pycache"):
            if cleanup.exists():
                shutil.rmtree(cleanup, ignore_errors=True)
        result = {
            "schema_version": "1.0", "project_id": brief.project_id, "display_name": brief.display_name,
            "status": status, "gate_count": len(gates), "passed_gates": sum(item.passed for item in gates),
            "failed_gates": sum(not item.passed for item in gates), "gates": [item.to_dict() for item in gates],
            "requirement_traceability": traceability,
            "tests": {key: value for key, value in tests.items() if key != "output"},
            "evidence_boundary": "Deterministic template-generated source; AST policy and bounded local tests are not a hostile-code sandbox.",
            "duration_ms": round((time.perf_counter() - started) * 1000, 3),
        }
        (target / "release_report.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = ArtifactManifest.build(target)
        result["artifact_count"] = manifest["artifact_count"]
        (target / "release_report.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = ArtifactManifest.build(target)
        (target / "artifact_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return result

    @staticmethod
    def _write_files(root: Path, files: dict[str, str]) -> None:
        root.mkdir(parents=True, exist_ok=True)
        resolved_root = root.resolve()
        for relative, content in files.items():
            path = (root / relative).resolve()
            try:
                path.relative_to(resolved_root)
            except ValueError as exc:
                raise ValueError(f"generated file escapes workspace: {relative}") from exc
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    @staticmethod
    def _trace_requirements(brief, root: Path, files: dict[str, str]) -> dict[str, Any]:
        test_names: set[str] = set()
        for relative, content in files.items():
            if relative.startswith("tests/") and relative.endswith(".py"):
                import ast
                tree = ast.parse(content)
                test_names.update(node.name for node in ast.walk(tree)
                                  if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"))
        rows = [{"requirement_id": item.requirement_id, "acceptance_test": item.acceptance_test,
                 "mapped": item.acceptance_test in test_names} for item in brief.requirements]
        return {"passed": all(item["mapped"] for item in rows), "requirement_count": len(rows),
                "mapped_count": sum(item["mapped"] for item in rows), "requirements": rows}

    @staticmethod
    def _cli_smoke(root: Path, package: str, output_dir: Path) -> dict[str, Any]:
        import json
        import os
        import subprocess
        import sys
        import time
        case_path = output_dir / "cli_sample_case.json"
        case_path.write_text(json.dumps({"case_id": "smoke-case", "events": [
            {"event_id": "event-1", "severity": "high", "source": "generated-smoke"},
            {"event_id": "event-2", "severity": "low", "source": "generated-smoke"},
        ]}), encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8",
               "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(root / "src")}
        started = time.perf_counter()
        try:
            process = subprocess.run([sys.executable, "-m", package, str(case_path)], cwd=output_dir,
                                     env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     timeout=10.0, check=False)
            try:
                payload = json.loads(process.stdout)
            except json.JSONDecodeError:
                payload = None
            passed = process.returncode == 0 and isinstance(payload, dict) and payload.get("score") == 35
            return {"passed": passed, "returncode": process.returncode,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                    "output": process.stdout, "observed_score": payload.get("score") if isinstance(payload, dict) else None}
        except subprocess.TimeoutExpired as exc:
            raw = exc.stdout or ""
            return {"passed": False, "returncode": None,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 3),
                    "output": raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw,
                    "error": "CLI smoke timeout"}

    @staticmethod
    def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, sort_keys=True) + "\n")

    @staticmethod
    def _record(events: list[dict[str, Any]], event_type: str, payload: dict[str, Any]) -> None:
        events.append({"sequence": len(events) + 1, "event_type": event_type,
                       "occurred_at": datetime.now(timezone.utc).isoformat(), "payload": payload})

    @staticmethod
    def _write_readme(target: Path, title: str, gates: list[GateOutcome], traceability: dict[str, Any], generated) -> None:
        rows = ["# Software factory release bundle", "", f"Project: **{title}**", "",
                "## Quality gates", "", "| Gate | Status | Duration (ms) |", "|---|---:|---:|"]
        rows.extend(f"| {item.name} | {'PASS' if item.passed else 'FAIL'} | {item.duration_ms:.3f} |" for item in gates)
        rows += ["", "## Requirement traceability", "", f"Mapped {traceability['mapped_count']}/{traceability['requirement_count']} requirements to named acceptance tests.", "",
                 "## Generated source files", "", *[f"- `{item.path}` ({item.size_bytes} bytes; SHA-256 `{item.sha256[:12]}…`)" for item in generated], "",
                 "## Evidence boundary", "", "Template-generated code was statically scanned and executed in a bounded local subprocess. "
                 "This is not a hostile-code isolation boundary; do not run arbitrary untrusted generated code in this environment.", ""]
        (target / "README.md").write_text("\n".join(rows), encoding="utf-8")
