"""Command-line interface for deterministic demos, end-to-end workflows, and Groq."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .demos import DEMO_REGISTRY, run_all_demos, run_demo
from .observability import json_safe
from .pipeline import run_invoice_quality_pipeline
from .runtime import GroqProvider, Message, ModelError
from .trajectory_audit import audit_trajectory
from .topic_labs import discover_scenarios, run_all_topic_labs, run_topic_lab
from .topic_projects.runner import PROJECTS, run_all_projects, run_project


def _write_json(payload: dict[str, object], output: str | None) -> None:
    rendered = json.dumps(json_safe(payload), indent=2, sort_keys=True, allow_nan=False)
    if output:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered + "\n", encoding="utf-8")
        print(f"Wrote {target}")
    else:
        print(rendered)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentlab",
        description="Runnable agent systems engineering portfolio with offline-first experiments",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="run one demo or all demos")
    demo.add_argument("name", choices=["all", *DEMO_REGISTRY.keys()])
    demo.add_argument("--output")

    workflow = sub.add_parser("workflow", help="run an end-to-end sample project")
    workflow.add_argument("name", choices=["invoice-quality"])
    workflow.add_argument(
        "--input", default="examples/projects/invoice-quality/input/invoices.csv",
        help="input CSV path",
    )
    workflow.add_argument(
        "--brief", default="examples/projects/invoice-quality/specs/brief.json",
        help="structured project brief JSON",
    )
    workflow.add_argument(
        "--output-dir", default="reports/end_to_end/latest",
        help="directory for all run artifacts",
    )
    workflow.add_argument("--run-id", help="optional stable ID for trace correlation")

    audit = sub.add_parser("audit-trajectory", help="audit a JSONL execution trajectory")
    audit.add_argument("path", help="trajectory JSONL file")
    audit.add_argument("--allowed-tools", default="profile_csv,remediate_csv", help="comma-separated allowlist")
    audit.add_argument("--output", help="optional JSON report path")

    topic_lab = sub.add_parser("topic-lab", help="run an end-to-end walkthrough for one topic or all 19 topics")
    topic_lab.add_argument("name", help="topic slug or 'all'")
    topic_lab.add_argument("--output-dir", default="reports/topic-labs/latest", help="artifact output directory")
    topic_lab.add_argument("--scenario-dir", default="examples/topic-labs", help="topic scenario directory")

    sub.add_parser("list-demos", help="list all deterministic offline demos")
    sub.add_parser("list-topic-labs", help="list all 19 end-to-end topic lab slugs")
    project_lab = sub.add_parser("project-lab", help="run one or all independent topic project workflows")
    project_lab.add_argument("name", choices=["all", *PROJECTS.keys()])
    project_lab.add_argument("--output-dir", default="reports/topic-projects/latest")
    project_lab.add_argument("--timeout", type=float, default=180.0)

    use_case = sub.add_parser("use-case", help="run a complete vertical application sample")
    use_case.add_argument("name", choices=["support-desk", "incident-operations", "evaluation-workbench",
                                            "software-delivery-factory", "browser-cua"])
    use_case.add_argument("--output-dir", default="reports/use-cases/latest")
    use_case.add_argument("--tickets", default="examples/projects/support-desk/input/tickets.jsonl")
    use_case.add_argument("--knowledge-dir", default="examples/projects/support-desk/kb")
    use_case.add_argument("--incidents", default="examples/projects/incident-operations/input/incidents.jsonl")
    use_case.add_argument("--policy", default="examples/projects/support-desk/specs/policy.json",
                          help="support-desk policy JSON")
    use_case.add_argument("--approval-policy", default="examples/projects/incident-operations/specs/approval-policy.json",
                          help="incident-operations approval policy JSON")
    use_case.add_argument("--evaluation-cases", default="examples/projects/evaluation-workbench/input/cases.jsonl")
    use_case.add_argument("--evaluation-policy", default="examples/projects/evaluation-workbench/specs/evaluation-policy.json")
    use_case.add_argument("--release-brief", default="examples/projects/software-delivery-factory/specs/brief.json",
                          help="structured release brief for software-delivery-factory")
    use_case.add_argument("--task", default="examples/projects/browser-cua/specs/task.json",
                          help="browser CUA task JSON")
    use_case.add_argument("--fixture-root", default="examples/projects/browser-cua/input",
                          help="directory containing local HTML fixtures")
    use_case.add_argument("--browser-executable", help="optional Chromium executable path")
    use_case.add_argument("--browser-policy", default="examples/projects/browser-cua/specs/policy.json",
                          help="strict JSON action allowlist and browser execution policy")

    benchmark = sub.add_parser("benchmark-architectures", help="run a seeded synthetic architecture benchmark")
    benchmark.add_argument("--dataset", default="examples/benchmarks/architecture-scenarios.jsonl")
    benchmark.add_argument("--output-dir", default="reports/benchmarks/latest")
    benchmark.add_argument("--seeds", default="11,29,47,71,101")

    serve = sub.add_parser("serve", help="start the optional local FastAPI control plane")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--data-dir", default="reports/control-plane")
    sub.add_parser("groq-smoke-test", help="make one live Groq chat completion")
    ask = sub.add_parser("ask-groq", help="send one prompt to the configured Groq model")
    ask.add_argument("prompt", nargs="+")

    args = parser.parse_args(argv)
    if args.command == "demo":
        result = run_all_demos() if args.name == "all" else {
            "provider": "deterministic/offline", "demo": args.name, "result": run_demo(args.name),
        }
        _write_json(result, args.output)
        if args.name == "all" and result["failed"]:
            return 1
        return 0

    if args.command == "workflow":
        try:
            result = run_invoice_quality_pipeline(
                args.input, args.brief, args.output_dir, run_id=args.run_id,
            )
            _write_json(result, None)
            print(f"Artifacts: {Path(args.output_dir).resolve()}")
            return 0 if result["status"] == "passed" else 1
        except Exception as exc:
            _write_json({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, None)
            return 2

    if args.command == "audit-trajectory":
        allowed_tools = {item.strip() for item in args.allowed_tools.split(",") if item.strip()}
        report = audit_trajectory(args.path, allowed_tools=allowed_tools).to_dict()
        _write_json(report, args.output)
        return 0 if report["passed"] else 1

    if args.command == "topic-lab":
        try:
            if args.name == "all":
                report = run_all_topic_labs(output_dir=args.output_dir, scenario_dir=args.scenario_dir)
                _write_json(report, None)
                print(f"Artifacts: {Path(args.output_dir).resolve()}")
                return 0 if report["status"] == "passed" else 1
            result = run_topic_lab(args.name, output_dir=args.output_dir, scenario_dir=args.scenario_dir)
            _write_json(result, None)
            print(f"Artifacts: {Path(args.output_dir).resolve()}")
            return 0 if result["status"] == "passed" else 1
        except Exception as exc:
            _write_json({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, None)
            return 2

    if args.command == "list-topic-labs":
        try:
            scenarios = discover_scenarios()
            _write_json({"count": len(scenarios), "topic_labs": list(scenarios)}, None)
            return 0
        except Exception as exc:
            print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
            return 2

    if args.command == "project-lab":
        try:
            if args.name == "all":
                report = run_all_projects(output_dir=args.output_dir, timeout_seconds=args.timeout)
                _write_json(report, None)
                return 0 if report["status"] == "passed" else 1
            target = Path(args.output_dir) / args.name
            report = run_project(args.name, output_dir=target, timeout_seconds=args.timeout)
            _write_json(report, None)
            return 0 if report["status"] == "passed" else 1
        except Exception as exc:
            _write_json({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, None)
            return 2

    if args.command == "use-case":
        try:
            if args.name == "support-desk":
                from .use_cases.support_desk import SupportDeskApplication
                report = SupportDeskApplication(knowledge_dir=args.knowledge_dir, policy_path=args.policy).run(
                    args.tickets, output_dir=args.output_dir,
                )
            elif args.name == "incident-operations":
                from .use_cases.incident_operations import IncidentOperationsApplication
                report = IncidentOperationsApplication(policy_path=args.approval_policy).run(
                    args.incidents, output_dir=args.output_dir,
                )
            elif args.name == "evaluation-workbench":
                from .use_cases.evaluation_workbench import EvaluationWorkbench
                report = EvaluationWorkbench(policy_path=args.evaluation_policy).run(
                    args.evaluation_cases, output_dir=args.output_dir,
                )
            elif args.name == "software-delivery-factory":
                from .software_factory import SoftwareDeliveryFactory
                report = SoftwareDeliveryFactory().run(args.release_brief, output_dir=args.output_dir)
            else:
                from .browser_cua import BrowserActionPolicy, BrowserCUAApplication
                browser_policy = BrowserActionPolicy.from_json(args.browser_policy)
                report = BrowserCUAApplication(policy=browser_policy, executable_path=args.browser_executable).run(
                    args.task, fixture_root=args.fixture_root, output_dir=args.output_dir,
                )
            _write_json(report, None)
            return 0 if report.get("status") in {"passed", "partial", "completed"} else 1
        except Exception as exc:
            _write_json({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, None)
            return 2

    if args.command == "benchmark-architectures":
        try:
            from .benchmarking import ArchitectureBenchmark, load_cases
            from .benchmarking.reporting import write_report
            seeds = tuple(int(part.strip()) for part in args.seeds.split(",") if part.strip())
            report = ArchitectureBenchmark().run(
                load_cases(args.dataset), seeds=seeds,
            )
            artifacts = write_report(report, args.output_dir)
            _write_json({
                "status": "passed", "case_count": report.case_count,
                "trial_count": report.trial_count,
                "architectures": [item.to_dict() for item in report.architectures],
                "paired_differences": report.paired_differences, "artifacts": artifacts,
            }, None)
            return 0
        except Exception as exc:
            _write_json({"status": "error", "error": f"{type(exc).__name__}: {exc}"}, None)
            return 2

    if args.command == "serve":
        try:
            import uvicorn
            from .control_plane.app import create_app
            app = create_app(data_dir=args.data_dir)
            uvicorn.run(app, host=args.host, port=args.port, log_level="info")
            return 0
        except ImportError as exc:
            print("Install the server extra: pip install -e '.[server]'", file=sys.stderr)
            return 2
        except Exception as exc:
            print(json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
            return 2

    if args.command == "list-demos":
        _write_json({"count": len(DEMO_REGISTRY), "demos": list(DEMO_REGISTRY)}, None)
        return 0

    if args.command in {"groq-smoke-test", "ask-groq"}:
        try:
            provider = GroqProvider()
            prompt = "Reply with exactly: GROQ_OK" if args.command == "groq-smoke-test" else " ".join(args.prompt)
            result = provider.complete([Message("user", prompt)], max_tokens=80)
            payload = {
                "status": "success", "provider": result.provider, "model": result.model,
                "response": result.text, "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
            }
            _write_json(payload, None)
            return 0
        except ModelError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
            return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
