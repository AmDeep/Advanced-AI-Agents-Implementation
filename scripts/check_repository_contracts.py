"""Check documentation links and structured fixture syntax using stdlib only."""
from __future__ import annotations
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
LINK_PATTERN = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def main() -> int:
    issues: list[str] = []
    markdown_files = sorted(ROOT.rglob("*.md"))
    for markdown in markdown_files:
        text = markdown.read_text(encoding="utf-8")
        for raw_target in LINK_PATTERN.findall(text):
            target = raw_target.strip().split()[0].strip("<>")
            parsed = urlparse(target)
            if parsed.scheme or target.startswith("#") or not parsed.path:
                continue
            relative = unquote(parsed.path)
            resolved = (markdown.parent / relative).resolve()
            try:
                resolved.relative_to(ROOT)
            except ValueError:
                issues.append(f"{markdown.relative_to(ROOT)}: link escapes repository: {target}")
                continue
            if not resolved.exists():
                issues.append(f"{markdown.relative_to(ROOT)}: broken local link: {target}")

    structured_files = sorted(ROOT.rglob("*.json"))
    for file_path in structured_files:
        try:
            json.loads(file_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            issues.append(f"{file_path.relative_to(ROOT)}: invalid JSON: {exc}")

    jsonl_files = sorted(ROOT.rglob("*.jsonl"))
    for file_path in jsonl_files:
        try:
            line_no = 0
            for line_no, line in enumerate(file_path.read_text(encoding="utf-8").splitlines(), start=1):
                if line.strip():
                    json.loads(line)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            issues.append(f"{file_path.relative_to(ROOT)}:{line_no}: invalid JSONL: {exc}")

    topic_files = sorted((ROOT / "docs/topics").glob("[0-9][0-9]-*.md"))
    if len(topic_files) != 19:
        issues.append(f"expected 19 topic documents, found {len(topic_files)}")
    for schema in sorted((ROOT / "schemas").glob("*.schema.json")):
        try:
            document = json.loads(schema.read_text(encoding="utf-8"))
        except Exception:
            continue
        for required in ("$schema", "$id", "type", "properties"):
            if required not in document:
                issues.append(f"{schema.relative_to(ROOT)}: schema missing {required}")

    scenario_files = sorted((ROOT / "examples/topic-labs").glob("[0-9][0-9]-*/scenario.json"))
    if len(scenario_files) != 19:
        issues.append(f"expected 19 topic-lab scenarios, found {len(scenario_files)}")
    for scenario_path in scenario_files:
        try:
            scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for required in ("topic_id", "slug", "title", "objective", "workflow", "acceptance_checks", "references", "implementation_files", "test_files", "runtime_boundary"):
            if required not in scenario:
                issues.append(f"{scenario_path.relative_to(ROOT)}: missing field {required}")
        for key in ("implementation_files", "test_files"):
            for target in scenario.get(key, []):
                if not (ROOT / target).is_file():
                    issues.append(f"{scenario_path.relative_to(ROOT)}: missing {key} target {target}")
        for url in scenario.get("references", []):
            if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                issues.append(f"{scenario_path.relative_to(ROOT)}: invalid reference URL {url!r}")
        lab_readme = scenario_path.parent / "README.md"
        if not lab_readme.is_file():
            issues.append(f"{scenario_path.relative_to(ROOT)}: missing topic lab README")

    for required_file in (
        ROOT / "formal/AgentQueue.tla", ROOT / "formal/AgentQueue.cfg",
        ROOT / "formal/AgentTaskLifecycle.tla", ROOT / "formal/AgentTaskLifecycle.cfg",
        ROOT / "docs/formal-methods/tla-queue-model.md", ROOT / "docs/formal-methods/tla-task-lifecycle-model.md",
        ROOT / "src/agentlab/a2a.py", ROOT / "tests/test_a2a_lifecycle.py",
        ROOT / "examples/a2a/README.md", ROOT / "examples/a2a/agent-card-study-fixture.json",
        ROOT / "examples/a2a/local-agent-descriptor.json", ROOT / "examples/a2a/local-task-record.json",
        ROOT / "schemas/local-agent-descriptor.schema.json", ROOT / "schemas/local-task-record.schema.json",
        ROOT / "examples/grading/grader-config.json", ROOT / "examples/grading/rule-grader-calibration.jsonl",
        ROOT / "docs/research/source-catalog.md", ROOT / "docs/research/implementation-playbook.md",
        ROOT / "schemas/topic-lab-scenario.schema.json", ROOT / "schemas/topic-lab-event.schema.json",
        ROOT / "schemas/topic-lab-artifact-manifest.schema.json", ROOT / "scripts/validate_topic_lab_schemas.py",
        ROOT / "docs/operations/sandbox-deployment.md", ROOT / "docs/operations/cua-deployment.md",
        ROOT / "src/agentlab/engine/workflow.py", ROOT / "src/agentlab/engine/journal.py",
        ROOT / "src/agentlab/engine/security.py", ROOT / "src/agentlab/topic_projects/runner.py",
        ROOT / "docs/architecture-v2.md", ROOT / "docs/architecture-v3.md", ROOT / "docs/topic-project-implementations.md",
        ROOT / "docs/research/reference-implementation-map.md", ROOT / "docs/operations/production-readiness-matrix.md",
        ROOT / "docs/projects/support-desk.md", ROOT / "docs/projects/incident-operations.md",
        ROOT / "docs/control-plane.md", ROOT / "docs/operations/observability.md",
        ROOT / "examples/telemetry/README.md", ROOT / "examples/telemetry/telemetry_sink_demo.py",
        ROOT / "schemas/support-policy.schema.json", ROOT / "schemas/incident-approval-policy.schema.json",
        ROOT / "schemas/evaluation-case.schema.json", ROOT / "schemas/evaluation-policy.schema.json",
        ROOT / "src/agentlab/use_cases/evaluation_workbench.py", ROOT / "src/agentlab/evaluation_workbench/__init__.py",
        ROOT / "src/agentlab/evaluation_workbench/models.py", ROOT / "src/agentlab/evaluation_workbench/policy.py",
        ROOT / "src/agentlab/evaluation_workbench/graders.py", ROOT / "src/agentlab/evaluation_workbench/application.py",
        ROOT / "tests/test_evaluation_workbench.py",
        ROOT / "examples/projects/evaluation-workbench/README.md",
        ROOT / "examples/projects/evaluation-workbench/input/cases.jsonl",
        ROOT / "examples/projects/evaluation-workbench/specs/evaluation-policy.json",
        ROOT / "src/agentlab/engine/telemetry.py", ROOT / "schemas/support-ticket.schema.json",
        ROOT / "schemas/incident.schema.json", ROOT / "schemas/topic-project-run.schema.json",
        ROOT / "tests/test_engine_workflow_runtime.py", ROOT / "tests/test_use_case_applications.py",
        ROOT / "tests/test_control_plane.py", ROOT / "tests/test_topic_projects.py",
        ROOT / "src/agentlab/browser_cua/__init__.py", ROOT / "src/agentlab/browser_cua/models.py",
        ROOT / "src/agentlab/browser_cua/policy.py", ROOT / "src/agentlab/browser_cua/privacy.py",
        ROOT / "src/agentlab/browser_cua/session.py", ROOT / "src/agentlab/browser_cua/agent.py",
        ROOT / "src/agentlab/browser_cua/application.py", ROOT / "tests/test_browser_cua.py",
        ROOT / "schemas/browser-task.schema.json", ROOT / "schemas/browser-cua-policy.schema.json", ROOT / "docs/projects/browser-cua.md", ROOT / "scripts/verify_browser_cua_artifacts.py",
        ROOT / "examples/projects/browser-cua/README.md", ROOT / "examples/projects/browser-cua/specs/task.json",
        ROOT / "examples/projects/browser-cua/input/report_dashboard.html",
        ROOT / "examples/projects/browser-cua/expected/result.json", ROOT / "examples/projects/browser-cua/expected/policy-rejection.json",
    ):
        if not required_file.is_file():
            issues.append(f"required research artifact missing: {required_file.relative_to(ROOT)}")

    print(json.dumps({
        "markdown_files": len(markdown_files),
        "local_links_checked": sum(len(LINK_PATTERN.findall(file.read_text(encoding="utf-8"))) for file in markdown_files),
        "json_files": len(structured_files),
        "jsonl_files": len(jsonl_files),
        "topic_documents": len(topic_files),
        "topic_lab_scenarios": len(scenario_files),
        "issues": issues,
        "passed": not issues,
    }, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
