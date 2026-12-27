"""Executable, evidence-producing walkthroughs for all 19 portfolio topics.

A topic lab executes a registered implementation from ``agentlab.demos`` using
an explicit scenario contract. The lab runner then evaluates acceptance checks,
records a top-level event trace, and writes a checksummed output bundle.

The top-level trace describes the lab lifecycle; it is not a provider/model trace.
The underlying demo result is preserved verbatim as a separate artifact.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import uuid
from typing import Any

from .demos import DEMO_REGISTRY, run_demo
from .observability import json_safe

DEFAULT_SCENARIO_DIR = Path("examples/topic-labs")


class TopicLabError(RuntimeError):
    """Raised when a lab scenario is missing or malformed."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise TopicLabError(f"scenario file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise TopicLabError(f"invalid scenario JSON {path}:{exc.lineno}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise TopicLabError(f"scenario must be a JSON object: {path}")
    return value


def discover_scenarios(scenario_dir: str | Path = DEFAULT_SCENARIO_DIR) -> dict[str, Path]:
    base = Path(scenario_dir)
    if not base.is_dir():
        raise TopicLabError(f"topic scenario directory does not exist: {base}")
    found: dict[str, Path] = {}
    for path in sorted(base.glob("[0-9][0-9]-*/scenario.json")):
        spec = _read_json(path)
        slug = spec.get("slug")
        demo = spec.get("demo")
        if not isinstance(slug, str) or not slug.strip():
            raise TopicLabError(f"scenario slug is missing: {path}")
        if not isinstance(demo, str) or demo not in DEMO_REGISTRY:
            raise TopicLabError(f"scenario has unknown demo {demo!r}: {path}")
        if slug in found:
            raise TopicLabError(f"duplicate scenario slug: {slug}")
        found[slug] = path
    return found


def _resolve_path(root: dict[str, Any], expression: str) -> Any:
    current: Any = root
    for part in expression.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            raise KeyError(expression)
    return current


def _check_one(result: dict[str, Any], check: dict[str, Any]) -> dict[str, Any]:
    path = check.get("path")
    op = check.get("op")
    expected = check.get("value")
    if not isinstance(path, str) or not path:
        raise TopicLabError("acceptance check path must be a non-empty string")
    if not isinstance(op, str) or op not in {
        "eq", "true", "false", "null", "gte", "lte", "gt", "lt",
        "len_eq", "len_gte", "len_lte", "contains",
    }:
        raise TopicLabError(f"unsupported acceptance operator: {op!r}")
    try:
        actual = _resolve_path(result, path)
    except KeyError:
        return {"path": path, "operator": op, "expected": expected, "actual": None, "passed": False, "error": "path_not_found"}

    passed = False
    if op == "eq":
        passed = actual == expected and type(actual) is type(expected) if isinstance(expected, bool) or expected is None else actual == expected
    elif op == "true":
        passed = actual is True
        expected = True
    elif op == "false":
        passed = actual is False
        expected = False
    elif op == "null":
        passed = actual is None
        expected = None
    elif op in {"gte", "lte", "gt", "lt"}:
        numeric = isinstance(actual, (int, float)) and not isinstance(actual, bool)
        target = isinstance(expected, (int, float)) and not isinstance(expected, bool)
        if numeric and target:
            passed = {"gte": actual >= expected, "lte": actual <= expected, "gt": actual > expected, "lt": actual < expected}[op]
    elif op.startswith("len_"):
        try:
            actual_len = len(actual)
        except TypeError:
            actual_len = None
        if actual_len is not None and isinstance(expected, int) and not isinstance(expected, bool):
            passed = {"len_eq": actual_len == expected, "len_gte": actual_len >= expected, "len_lte": actual_len <= expected}[op]
            actual = actual_len
    elif op == "contains":
        try:
            passed = expected in actual
        except TypeError:
            passed = False
    return {"path": path, "operator": op, "expected": expected, "actual": json_safe(actual), "passed": bool(passed)}


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(value), indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def _event(run_id: str, sequence: int, event_name: str, **payload: Any) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "run_id": run_id,
        "sequence": sequence,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "event": event_name,
        "payload": json_safe(payload),
    }


def run_topic_lab(
    slug: str,
    *,
    output_dir: str | Path,
    scenario_dir: str | Path = DEFAULT_SCENARIO_DIR,
) -> dict[str, Any]:
    scenarios = discover_scenarios(scenario_dir)
    if slug not in scenarios:
        raise TopicLabError(f"unknown topic lab {slug!r}; available: {', '.join(scenarios)}")
    scenario_path = scenarios[slug]
    spec = _read_json(scenario_path)
    required = ("topic_id", "title", "objective", "workflow", "acceptance_checks")
    missing = [key for key in required if key not in spec]
    if missing:
        raise TopicLabError(f"scenario missing required fields: {', '.join(missing)}")
    if not isinstance(spec["workflow"], list) or not spec["workflow"]:
        raise TopicLabError("scenario workflow must be a non-empty array")
    if not isinstance(spec["acceptance_checks"], list) or not spec["acceptance_checks"]:
        raise TopicLabError("scenario acceptance_checks must be a non-empty array")

    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    run_id = str(uuid.uuid4())
    started = time.perf_counter()
    workflow_steps = spec["workflow"]
    events = [_event(run_id, 1, "topic_started", topic_id=spec["topic_id"], slug=slug, demo=spec["demo"])]
    events.append(_event(
        run_id, 2, "workflow_contract_recorded",
        workflow_step_count=len(workflow_steps),
        workflow_steps=workflow_steps,
        implementation_files=spec.get("implementation_files", []),
        test_files=spec.get("test_files", []),
    ))

    demo_result = run_demo(spec["demo"])
    events.append(_event(run_id, 3, "implementation_completed", demo=spec["demo"], result_keys=sorted(demo_result)))

    checks = [_check_one(demo_result, check) for check in spec["acceptance_checks"]]
    for index, check in enumerate(checks, start=4):
        events.append(_event(run_id, index, "acceptance_check", **check))

    passed = bool(checks) and all(item["passed"] for item in checks)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
    events.append(_event(
        run_id, len(events) + 1, "finish", status="passed" if passed else "failed",
        acceptance_passed=sum(item["passed"] for item in checks), acceptance_total=len(checks),
        final_answer="All topic-lab acceptance checks passed." if passed else "Topic-lab acceptance checks did not all pass.",
    ))

    acceptance = {
        "topic_id": spec["topic_id"], "slug": slug, "passed": passed,
        "passed_count": sum(item["passed"] for item in checks), "total_count": len(checks),
        "checks": checks,
    }
    metrics = {
        "topic_id": spec["topic_id"], "slug": slug, "runtime_ms": elapsed_ms,
        "acceptance_rate": round(acceptance["passed_count"] / acceptance["total_count"], 4),
        "acceptance_passed": acceptance["passed_count"], "acceptance_total": acceptance["total_count"],
        "event_count": len(events), "provider_mode": spec.get("provider", "deterministic/offline"),
    }
    run_record = {
        "schema_version": "1.0", "run_id": run_id, "topic_id": spec["topic_id"],
        "slug": slug, "title": spec["title"], "objective": spec["objective"],
        "status": "passed" if passed else "failed", "demo": spec["demo"],
        "scenario_path": str(scenario_path), "provider": spec.get("provider", "deterministic/offline"),
        "runtime_ms": elapsed_ms, "evidence_boundary": spec.get("evidence_boundary", ""),
        "environment": {
            "python_version": sys.version.split()[0],
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "execution_mode": "deterministic/offline",
        },
    }
    workflow_record = {
        "schema_version": "1.0",
        "topic_id": spec["topic_id"],
        "slug": slug,
        "objective": spec["objective"],
        "workflow_steps": [
            {"step": index, "description": description, "execution_binding": "mapped_reference_demo"}
            for index, description in enumerate(spec["workflow"], start=1)
        ],
        "implementation_files": spec.get("implementation_files", []),
        "test_files": spec.get("test_files", []),
        "failure_modes": spec.get("failure_modes", []),
        "controls": spec.get("controls", []),
        "expected_artifacts": spec.get("expected_artifacts", []),
        "runtime_boundary": spec.get("runtime_boundary", spec.get("evidence_boundary", "")),
        "execution_note": (
            "The registered deterministic demo executes as one reference workflow. "
            "The workflow_steps array is the documented process contract; it is not a claim "
            "that each prose step was independently scheduled as a separate runtime operation."
        ),
    }
    readme_lines = [
        f"# {spec['title']} — execution evidence",
        "",
        f"- **Status:** {run_record['status']}",
        f"- **Run ID:** `{run_id}`",
        f"- **Topic:** `{spec['topic_id']}`",
        f"- **Reference demo:** `{spec['demo']}`",
        f"- **Runtime:** {elapsed_ms} ms",
        f"- **Acceptance:** {acceptance['passed_count']}/{acceptance['total_count']}",
        "",
        "## Objective",
        "",
        spec["objective"],
        "",
        "## End-to-end flow",
        "",
    ]
    readme_lines.extend(f"{index}. {step}" for index, step in enumerate(spec["workflow"], start=1))
    readme_lines += ["", "## Acceptance checks", "", "| Path | Operator | Expected | Actual | Result |", "|---|---|---:|---:|---|"]
    for item in checks:
        readme_lines.append(
            f"| `{item['path']}` | `{item['operator']}` | `{json.dumps(item['expected'], ensure_ascii=False)}` | "
            f"`{json.dumps(item['actual'], ensure_ascii=False)}` | {'PASS' if item['passed'] else 'FAIL'} |"
        )
    readme_lines += ["", "## Implementation map", ""]
    readme_lines.extend(f"- `{path}`" for path in spec.get("implementation_files", []))
    readme_lines += ["", "## Regression tests", ""]
    readme_lines.extend(f"- `{path}`" for path in spec.get("test_files", []))
    readme_lines += ["", "## Failure modes and controls", ""]
    for failure in spec.get("failure_modes", []):
        readme_lines.append(f"- Failure: {failure}")
    for control in spec.get("controls", []):
        readme_lines.append(f"- Control: {control}")
    readme_lines += ["", "## Artifacts", ""]
    readme_lines.extend([
        "- `scenario.json`: exact input scenario and acceptance contract.",
        "- `workflow.json`: ordered process contract, code/test anchors and execution boundary.",
        "- `run.json`: run metadata and evidence boundary.",
        "- `result.json`: complete deterministic reference-demo output.",
        "- `acceptance.json`: expected/actual acceptance values.",
        "- `events.jsonl`: ordered lifecycle events, including the recorded workflow contract (not a provider/model token trace).",
        "- `metrics.json`: runtime and acceptance metrics.",
        "- `README.md`: this human-readable run report.",
        "- `artifact_manifest.json`: SHA-256 and byte length for the other artifacts.",
        "",
        "## Runtime and evidence boundary",
        "",
        spec.get("runtime_boundary", spec.get("evidence_boundary", "")),
        "",
        workflow_record["execution_note"],
        "",
    ])
    _write(target / "scenario.json", spec)
    _write(target / "run.json", run_record)
    _write(target / "workflow.json", workflow_record)
    _write(target / "result.json", demo_result)
    _write(target / "acceptance.json", acceptance)
    _write(target / "metrics.json", metrics)
    (target / "events.jsonl").write_text("".join(json.dumps(event, sort_keys=True) + "\n" for event in events), encoding="utf-8")
    (target / "README.md").write_text("\n".join(readme_lines), encoding="utf-8")

    manifest_files = []
    for path in sorted(item for item in target.iterdir() if item.is_file() and item.name != "artifact_manifest.json"):
        body = path.read_bytes()
        manifest_files.append({"path": path.name, "size_bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
    manifest = {
        "schema_version": "1.0", "run_id": run_id, "topic_id": spec["topic_id"],
        "files": manifest_files,
    }
    _write(target / "artifact_manifest.json", manifest)
    return {"status": run_record["status"], "topic_id": spec["topic_id"], "slug": slug,
            "run_id": run_id, "output_dir": str(target), "acceptance": acceptance, "metrics": metrics}


def run_all_topic_labs(
    *,
    output_dir: str | Path,
    scenario_dir: str | Path = DEFAULT_SCENARIO_DIR,
) -> dict[str, Any]:
    scenarios = discover_scenarios(scenario_dir)
    results: list[dict[str, Any]] = []
    for slug in scenarios:
        try:
            result = run_topic_lab(
                slug, output_dir=Path(output_dir) / slug, scenario_dir=scenario_dir,
            )
            # The suite index is a portable report. Keep paths relative to the
            # suite root so an extracted bundle never points at the builder.
            result["output_dir"] = slug
        except Exception as exc:
            result = {"status": "error", "slug": slug, "error": f"{type(exc).__name__}: {exc}"}
        results.append(result)
    passed = sum(row.get("status") == "passed" for row in results)
    failed = len(results) - passed
    report = {
        "schema_version": "1.0", "lab_count": len(results), "passed": passed,
        "failed": failed, "status": "passed" if failed == 0 and results else "failed",
        "results": results,
    }
    _write(Path(output_dir) / "index.json", report)
    summary = ["# Topic-lab suite results", "", f"- Status: **{report['status']}**", f"- Labs: {passed}/{len(results)} passed", "", "| Topic | Status | Acceptance | Runtime (ms) |", "|---|---:|---:|---:|"]
    for row in results:
        if row.get("status") == "passed" or row.get("status") == "failed":
            acc = row["acceptance"]
            met = row["metrics"]
            summary.append(f"| {row['slug']} | {row['status']} | {acc['passed_count']}/{acc['total_count']} | {met['runtime_ms']} |")
        else:
            summary.append(f"| {row.get('slug','unknown')} | error | — | — |")
    (Path(output_dir) / "README.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return report
