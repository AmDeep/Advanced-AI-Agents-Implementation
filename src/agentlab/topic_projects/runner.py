"""Run independent topic project workflows and create reproducible evidence bundles."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys
import time
import uuid
from typing import Any

from ..engine import SQLiteEventJournal, WorkflowEngine
from ..observability import json_safe

PROJECTS = {
    "agent-swarms": "agent_swarms",
    "persistent-agents": "persistent_agents",
    "formal-verification": "formal_verification",
    "graders-meta-verification": "grader_meta",
    "computer-use-agents": "cua",
    "cross-session-a2a": "a2a_coordination",
    "agent-sandboxes": "sandbox",
    "test-time-compute": "test_time_compute",
    "agent-evals-trajectories": "agent_evaluations",
    "rlvr-grpo-prm": "rlvr_grpo",
    "continual-learning": "continual_learning",
    "software-factories": "software_factory",
    "harness-engineering": "harness_engineering",
    "spec-driven-engineering": "spec_driven",
    "graph-loop-engineering": "graph_loop",
    "self-improving-memory": "memory_distillation",
    "long-horizon-reliability": "long_horizon",
    "context-engineering": "context_engineering",
    "model-token-routing": "model_routing",
}


def discover_projects() -> tuple[str, ...]:
    return tuple(PROJECTS)


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(payload), indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def _manifest(root: Path, run_id: str) -> dict[str, Any]:
    entries = []
    for path in sorted(item for item in root.rglob("*") if item.is_file() and item.name != "artifact_manifest.json"):
        if path.name in {"engine.sqlite3-wal", "engine.sqlite3-shm"}:
            continue
        raw = path.read_bytes()
        entries.append({"path": path.relative_to(root).as_posix(), "size_bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest()})
    return {"schema_version": "1.0", "run_id": run_id, "hash_algorithm": "sha256", "artifacts": entries}


def run_project(slug: str, *, output_dir: str | Path, timeout_seconds: float = 180.0,
                run_id: str | None = None) -> dict[str, Any]:
    if slug not in PROJECTS:
        raise KeyError(f"unknown topic project {slug!r}; available: {', '.join(PROJECTS)}")
    target = Path(output_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise FileExistsError(f"output directory must be empty: {target}")
    run_id = run_id or uuid.uuid4().hex
    if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 128:
        raise ValueError("run_id must be a non-empty string of at most 128 characters")
    module = importlib.import_module(f"agentlab.topic_projects.{PROJECTS[slug]}")
    definition = module.build()
    scenario = {
        "project_slug": slug,
        "workflow_name": definition.name,
        "workflow_version": definition.version,
        "description": f"Executable end-to-end reference workflow for {slug}.",
        "evidence_mode": "deterministic/offline",
        "external_side_effects": False,
    }
    inputs = {"project_id": slug, "description": scenario["description"]}
    _write_json(target / "scenario.json", scenario)
    _write_json(target / "inputs.json", {k: v for k, v in inputs.items() if k != "work_dir"})
    _write_json(target / "workflow.json", {
        "name": definition.name, "version": definition.version,
        "max_parallel_steps": definition.max_parallel_steps,
        "steps": [{"name": item.name, "depends_on": list(item.depends_on), "description": item.description,
                   "max_attempts": item.retry.max_attempts, "idempotent": item.idempotent,
                   "has_compensator": item.compensator is not None} for item in definition.steps],
    })
    journal = SQLiteEventJournal(target / "engine.sqlite3")
    started_at = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    result = WorkflowEngine(journal).run(definition, inputs, workflow_id=run_id, timeout_seconds=timeout_seconds)
    duration_ms = round((time.perf_counter() - started) * 1000, 3)
    for step_name, output in result.outputs.items():
        _write_json(target / "steps" / f"{step_name}.json", output)
    events = [event.to_dict() for event in journal.events(run_id)]
    with (target / "events.jsonl").open("w", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(json_safe(event), sort_keys=True, allow_nan=False) + "\n")
    chain = journal.verify(run_id)
    acceptance_result = result.outputs.get("verify", {})
    accepted = result.status == "completed" and acceptance_result.get("passed") is True and chain["valid"]
    report = {
        "schema_version": "1.0", "run_id": run_id, "project_slug": slug,
        "workflow_name": definition.name, "output_dir": ".",
        "status": "passed" if accepted else "failed",
        "started_at": started_at, "duration_ms": duration_ms,
        "completed_steps": list(result.completed_steps), "compensated_steps": list(result.compensated_steps),
        "errors": dict(result.errors), "acceptance": acceptance_result,
        "event_chain": chain,
        "environment": {"python": sys.version.split()[0], "implementation": platform.python_implementation(),
                        "platform": platform.platform(), "execution_mode": "deterministic/offline"},
    }
    _write_json(target / "result.json", result.to_dict())
    _write_json(target / "acceptance.json", {"passed": accepted, **acceptance_result})
    _write_json(target / "run_summary.json", report)
    readme = (
        f"# {slug}\n\n"
        f"Workflow: `{definition.name}` v`{definition.version}`.\n\n"
        "This reference project runs offline and uses deterministic or synthetic fixtures. "
        "It is designed to make the data flow, step graph, state changes, tests and evidence inspectable.\n\n"
        "## Steps\n\n" + "\n".join(
            f"{i}. **{item.name}** — {item.description or 'Execute workflow stage.'}" for i, item in enumerate(definition.steps, 1)
        ) + "\n\n## Outputs\n\n"
        "- `scenario.json`, `inputs.json`, `workflow.json`: project contract.\n"
        "- `steps/`: durable output from each completed stage.\n"
        "- `events.jsonl`, `engine.sqlite3`: append-only workflow events and idempotent result ledger.\n"
        "- `acceptance.json`, `run_summary.json`: outcomes and event-chain verification.\n"
        "- `artifact_manifest.json`: SHA-256 integrity manifest.\n"
    )
    (target / "README.md").write_text(readme, encoding="utf-8")
    _write_json(target / "artifact_manifest.json", _manifest(target, run_id))
    return {"project_slug": slug, "workflow_name": definition.name, "status": report["status"],
            "run_id": run_id, "output_dir": ".", "step_count": len(definition.steps),
            "event_count": len(events), "duration_ms": duration_ms, "acceptance": acceptance_result}


def run_all_projects(*, output_dir: str | Path, timeout_seconds: float = 180.0) -> dict[str, Any]:
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    results = []
    for slug in PROJECTS:
        destination = root / slug
        try:
            results.append(run_project(slug, output_dir=destination, timeout_seconds=timeout_seconds))
        except Exception as exc:
            results.append({"project_slug": slug, "status": "error", "error": f"{type(exc).__name__}: {exc}", "output_dir": slug})
    passed = sum(row.get("status") == "passed" for row in results)
    return {"status": "passed" if passed == len(PROJECTS) else "failed", "project_count": len(PROJECTS),
            "passed": passed, "failed": len(PROJECTS) - passed, "results": results}
