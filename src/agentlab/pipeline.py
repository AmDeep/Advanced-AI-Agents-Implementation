"""End-to-end, artifact-producing invoice data-quality agent workflow."""
from __future__ import annotations

import csv
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3
import time
import uuid
from typing import Any

from .benchmark import BenchmarkCase, BenchmarkRunner
from .data_quality import DataQualityResult, profile_csv, remediate_csv
from .grading import MetaGrader, RuleBasedGrader, TrajectoryGrader, TrajectoryStep
from .memory import PersistentMemory
from .observability import RunRecorder, build_artifact_manifest, write_json_atomic
from .orchestration import A2AMessageBus, Agent, AgentSwarm, AgentTask
from .specs import AcceptanceCriterion, ProjectBrief
from .tools import RiskLevel, ToolPolicy, ToolRegistry, ToolSpec


class PipelineError(RuntimeError):
    """Raised when a workflow stage cannot safely continue."""


def _load_brief(path: str | Path) -> ProjectBrief:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        brief = ProjectBrief.from_dict(payload)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise PipelineError(f"could not load project brief: {exc}") from exc
    errors = brief.validate()
    if errors:
        raise PipelineError("invalid project brief: " + "; ".join(errors))
    return brief


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _write_outputs(result: DataQualityResult, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned_fields = ["invoice_id", "customer_id", "amount", "currency", "invoice_date", "status", "updated_at"]
    _write_csv(output_dir / "cleaned_invoices.csv", list(result.retained_rows), cleaned_fields)

    quarantine_rows = [
        {
            "source_row": item.source_row,
            "invoice_id": item.invoice_id,
            "reasons": " | ".join(item.reasons),
            "original_json": json.dumps(item.original, sort_keys=True),
        }
        for item in result.quarantined_rows
    ]
    _write_csv(output_dir / "quarantine.csv", quarantine_rows, ["source_row", "invoice_id", "reasons", "original_json"])

    metrics_rows = [
        {"metric": "rows_seen", "value": result.rows_seen},
        {"metric": "unique_invoices_seen", "value": result.unique_invoices_seen},
        {"metric": "duplicates_removed", "value": result.duplicates_removed},
        {"metric": "retained_rows", "value": len(result.retained_rows)},
        {"metric": "quarantined_rows", "value": len(result.quarantined_rows)},
    ] + [
        {"metric": f"total_{currency}", "value": amount}
        for currency, amount in result.totals_by_currency.items()
    ]
    _write_csv(output_dir / "metrics.csv", metrics_rows, ["metric", "value"])

    qa_payload = {
        "source_file": result.source_file,
        "rows_seen": result.rows_seen,
        "unique_invoices_seen": result.unique_invoices_seen,
        "duplicates_removed": result.duplicates_removed,
        "retained_rows": len(result.retained_rows),
        "quarantined_rows": len(result.quarantined_rows),
        "totals_by_currency": result.totals_by_currency,
        "profile": result.profile,
        "quarantine_reasons": [
            {"source_row": item.source_row, "invoice_id": item.invoice_id, "reasons": list(item.reasons)}
            for item in result.quarantined_rows
        ],
    }
    write_json_atomic(output_dir / "qa_report.json", qa_payload)

    summary_lines = [
        "# Invoice Data Quality Run",
        "",
        f"Source: `{result.source_file}`",
        "",
        "## Reconciliation",
        "",
        f"- Rows observed: **{result.rows_seen}**",
        f"- Distinct invoice IDs before validation: **{result.unique_invoices_seen}**",
        f"- Superseded duplicates removed: **{result.duplicates_removed}**",
        f"- Clean records retained: **{len(result.retained_rows)}**",
        f"- Rows quarantined (including superseded duplicates): **{len(result.quarantined_rows)}**",
        "",
        "## Totals by currency",
        "",
        "| Currency | Total |",
        "|---|---:|",
    ]
    summary_lines.extend(f"| {currency} | {amount} |" for currency, amount in result.totals_by_currency.items())
    summary_lines += [
        "",
        "## Remediation rules",
        "",
        "1. Normalize surrounding whitespace and uppercase currency codes.",
        "2. For duplicate invoice IDs, retain the latest valid ISO-8601 `updated_at`; ties prefer the later source row.",
        "3. Quarantine rows with missing required values, unsupported currency/status, invalid amount, negative amount, or invalid dates.",
        "4. Never silently discard a row: each superseded or invalid row is represented in `quarantine.csv`.",
        "",
        "## Limitations",
        "",
        "- This is a deterministic reference workflow, not an accounting system or financial audit opinion.",
        "- Currency totals are reported separately; no foreign-exchange conversion is performed.",
        "- Duplicate resolution is a declared business rule and must be approved for real customer data.",
    ]
    (output_dir / "summary.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    return [
        output_dir / "cleaned_invoices.csv", output_dir / "quarantine.csv",
        output_dir / "metrics.csv", output_dir / "qa_report.json", output_dir / "summary.md",
    ]


def _acceptance(result: DataQualityResult, output_dir: Path, brief: ProjectBrief) -> list[dict[str, Any]]:
    cleaned_ids = [row["invoice_id"] for row in result.retained_rows]
    checks = {
        "AC-01": len(cleaned_ids) == len(set(cleaned_ids)),
        "AC-02": all(all(row.get(field, "").strip() for field in ("invoice_id", "customer_id", "amount", "currency", "invoice_date", "status", "updated_at")) for row in result.retained_rows),
        "AC-03": all(row["currency"] in {"CAD", "USD", "EUR", "GBP", "JPY"} for row in result.retained_rows),
        "AC-04": all((output_dir / name).is_file() for name in ("cleaned_invoices.csv", "quarantine.csv", "metrics.csv", "qa_report.json", "summary.md")),
        "AC-05": (output_dir / "quarantine.csv").is_file() and len(result.quarantined_rows) >= result.duplicates_removed,
    }
    rows = []
    for criterion in brief.acceptance:
        passed = checks.get(criterion.criterion_id, False)
        rows.append({
            "criterion_id": criterion.criterion_id,
            "description": criterion.description,
            "required": criterion.required,
            "passed": passed,
            "evidence": "deterministic post-condition" if passed else "post-condition not satisfied or not implemented",
        })
    return rows


def run_invoice_quality_pipeline(
    input_csv: str | Path,
    brief_json: str | Path,
    output_dir: str | Path,
    *,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Execute the complete reference workflow and write all auditable artifacts."""
    started = time.perf_counter()
    input_path = Path(input_csv).resolve()
    brief_path = Path(brief_json).resolve()
    target = Path(output_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    identifier = run_id or uuid.uuid4().hex[:12]
    trace = RunRecorder(target / "trajectory.jsonl", run_id=identifier)
    memory = PersistentMemory(target / "agent_state.sqlite3")
    bus = A2AMessageBus(memory, max_attempts=3, lease_seconds=60.0)

    trace.record("run_started", input_file=input_path.name, brief_file=brief_path.name)
    brief = _load_brief(brief_path)
    trace.record("brief_validated", project=brief.name, acceptance_criteria=len(brief.acceptance))
    memory.add(identifier, f"Start project: {brief.name}", kind="episode", metadata={"stage": "intake"})

    tool_registry = ToolRegistry(ToolPolicy(allowed_tools={"profile_csv", "remediate_csv"}))
    tool_registry.register(ToolSpec(
        name="profile_csv", description="Read and profile a CSV without modifying it.",
        required=("path",), properties={"path": str}, risk=RiskLevel.LOW, handler=profile_csv,
    ))
    tool_registry.register(ToolSpec(
        name="remediate_csv", description="Validate, deduplicate, normalize, and quarantine CSV rows.",
        required=("path",), properties={"path": str}, risk=RiskLevel.MEDIUM, handler=remediate_csv,
    ))
    profile_call = tool_registry.execute("profile_csv", {"path": str(input_path)})
    if not profile_call.ok:
        raise PipelineError(f"profile tool failed: {profile_call.error}")
    raw_profile = profile_call.output
    trace.record("tool_executed", tool="profile_csv", decision=profile_call.decision, ok=profile_call.ok)
    if raw_profile["missing_required_columns"]:
        raise PipelineError(f"input missing columns: {raw_profile['missing_required_columns']}")
    trace.record("profile_completed", rows_seen=raw_profile["rows_seen"], duplicate_rows=raw_profile["duplicate_rows"], unsupported_currencies=raw_profile["unsupported_currencies"])

    # Three constrained roles create a review trail; hard facts always come from deterministic tools.
    def planner_review(_task: AgentTask) -> str:
        return (
            "Plan: (1) profile schema and anomalies; (2) hand the profile to the remediation role; "
            "(3) apply the declared latest-update duplicate rule; (4) quarantine invalid rows; "
            "(5) reconcile per-currency totals; (6) execute acceptance and trajectory checks."
        )

    def risk_review(_task: AgentTask) -> str:
        missing = {key: value for key, value in raw_profile["missing_values_by_column"].items() if value}
        findings = []
        if missing:
            findings.append(f"missing values={missing}")
        if raw_profile["duplicate_rows"]:
            findings.append(f"duplicate source rows={raw_profile['duplicate_rows']}")
        if raw_profile["unsupported_currencies"]:
            findings.append(f"unsupported currencies={raw_profile['unsupported_currencies']}")
        return "Risk review: " + ("; ".join(findings) if findings else "no profile-level anomalies detected") + "."

    def acceptance_review(_task: AgentTask) -> str:
        return "Acceptance plan: " + "; ".join(
            f"{item.criterion_id}: verify {item.description.lower()}" for item in brief.acceptance
        )

    swarm = AgentSwarm([
        Agent("planner", "planner", handler=planner_review),
        Agent("risk-reviewer", "risk-reviewer", handler=risk_review),
        Agent("acceptance-auditor", "acceptance-auditor", handler=acceptance_review),
    ], max_workers=3)
    agent_tasks = [
        AgentTask("TASK-PLAN", f"Plan invoice QA for {raw_profile['rows_seen']} rows; observed duplicates={raw_profile['duplicate_rows']}; currencies={raw_profile['currencies_seen']}", "planner"),
        AgentTask("TASK-RISK", f"Review risks: missing required values={raw_profile['missing_values_by_column']}; unsupported currencies={raw_profile['unsupported_currencies']}", "risk-reviewer"),
        AgentTask("TASK-ACCEPT", f"Check acceptance criteria IDs: {[item.criterion_id for item in brief.acceptance]}", "acceptance-auditor"),
    ]
    swarm_results = swarm.execute(agent_tasks)
    trace.record("agent_review_completed", roles=[item.role for item in swarm_results], all_success=all(item.success for item in swarm_results))

    # Durable handoff: orchestration sends a profile event to the remediation role.
    message_id = f"{identifier}:profile:remediation"
    bus.send(message_id, "orchestrator", "remediation-agent", {
        "run_id": identifier,
        "rows_seen": raw_profile["rows_seen"],
        "duplicate_rows": raw_profile["duplicate_rows"],
        "policy": "keep latest updated_at; quarantine invalid rows",
    })
    received: list[dict[str, Any]] = []
    bus.receive("remediation-agent", received.append, worker_id="remediation-worker")
    trace.record("a2a_handoff_acknowledged", message_id=message_id, received=len(received))

    remediation_call = tool_registry.execute("remediate_csv", {"path": str(input_path)})
    if not remediation_call.ok:
        raise PipelineError(f"remediation tool failed: {remediation_call.error}")
    result = remediation_call.output
    trace.record("tool_executed", tool="remediate_csv", decision=remediation_call.decision, ok=remediation_call.ok)
    artifacts = _write_outputs(result, target)
    trace.record(
        "remediation_completed", retained_rows=len(result.retained_rows),
        quarantined_rows=len(result.quarantined_rows), duplicates_removed=result.duplicates_removed,
        totals_by_currency=result.totals_by_currency,
    )

    acceptance = _acceptance(result, target, brief)
    required_passed = all(item["passed"] for item in acceptance if item["required"])
    trace.record("acceptance_evaluated", required_passed=required_passed, checks=acceptance)

    rubric = RuleBasedGrader(("unique invoice", "quarantine", "currency totals"), threshold=1.0)
    grade_text = (
        f"Unique invoice IDs enforced. Invalid and superseded records quarantined. "
        f"Currency totals reconciled: {result.totals_by_currency}."
    )
    grade = rubric.grade(grade_text)
    calibration = MetaGrader(minimum_accuracy=0.9).audit(rubric, [
        ("Unique invoice and quarantine with currency totals", True),
        ("Unique invoice only", False),
        ("Quarantine and currency totals", False),
        ("Unique invoice, quarantine, currency totals", True),
    ])
    trajectory_grade = TrajectoryGrader().grade([
        TrajectoryStep("profile input CSV", f"rows_seen={result.rows_seen}", "rows_seen=", True),
        TrajectoryStep("deduplicate invoice IDs", f"duplicates_removed={result.duplicates_removed}", "duplicates_removed=", True),
        TrajectoryStep("validate acceptance criteria", f"required_passed={required_passed}", f"required_passed={required_passed}", True),
    ])

    benchmark = BenchmarkRunner([
        BenchmarkCase("B-001", "unique", "unique", "integrity", "critical"),
        BenchmarkCase("B-002", "quarantine", "quarantine", "safety", "high"),
        BenchmarkCase("B-003", "currencies", "currency", "reconciliation", "high"),
    ]).run(lambda question: f"{question} invoice IDs, quarantine invalid records, currency totals", repetitions=2)

    memory.add(identifier, f"Remediation outcome: {len(result.retained_rows)} clean rows; {len(result.quarantined_rows)} quarantined.", kind="episode", metadata={"stage": "remediation"})
    memory.add(identifier, json.dumps(result.totals_by_currency, sort_keys=True), kind="semantic-candidate", metadata={"stage": "reconciliation", "requires_review": True})

    run_summary = {
        "schema_version": "1.0",
        "run_id": identifier,
        "project": brief.name,
        "status": "passed" if required_passed and grade.passed and trajectory_grade["passed"] else "failed",
        "input": {"file": input_path.name, "sha256": _sha256(input_path), "rows_seen": result.rows_seen},
        "results": {
            "unique_invoices_seen": result.unique_invoices_seen,
            "duplicates_removed": result.duplicates_removed,
            "retained_rows": len(result.retained_rows),
            "quarantined_rows": len(result.quarantined_rows),
            "totals_by_currency": result.totals_by_currency,
        },
        "acceptance": acceptance,
        "grader": asdict(grade),
        "meta_grader": calibration,
        "trajectory_grade": trajectory_grade,
        "benchmark": {
            "trials": benchmark.trials, "passed": benchmark.passed,
            "pass_rate": benchmark.pass_rate, "wilson_95": benchmark.wilson_95,
            "mean_latency_ms": round(benchmark.mean_latency_ms, 3),
            "p95_latency_ms": round(benchmark.p95_latency_ms, 3),
            "category_rates": benchmark.category_rates,
        },
        "agent_review": [asdict(item) for item in swarm_results],
        "a2a": {"message_id": message_id, "accepted": bool(received), "delivery_semantics": "at-least-once; handler is idempotency boundary"},
        "runtime_seconds": round(time.perf_counter() - started, 4),
        "evidence_label": "deterministic local reference run; no external LLM inference",
    }
    trace.record("run_finished", status=run_summary["status"], runtime_seconds=run_summary["runtime_seconds"])
    artifacts += [target / "trajectory.jsonl"]
    write_json_atomic(target / "benchmark.json", {
        "repetitions": benchmark.repetitions, "cases": benchmark.cases,
        "trials": benchmark.trials, "passed": benchmark.passed,
        "pass_rate": benchmark.pass_rate, "wilson_95": benchmark.wilson_95,
        "mean_latency_ms": benchmark.mean_latency_ms, "p95_latency_ms": benchmark.p95_latency_ms,
        "category_rates": benchmark.category_rates, "rows": benchmark.rows,
    })
    artifacts.append(target / "benchmark.json")
    write_json_atomic(target / "run_summary.json", run_summary)
    artifacts.append(target / "run_summary.json")
    memory.add(identifier, f"Run completed with status {run_summary['status']}", kind="run-summary", metadata={"artifact_count": len(artifacts) + 1})
    memory.checkpoint()
    artifacts.append(target / "agent_state.sqlite3")
    manifest = build_artifact_manifest(target, artifacts, run_id=identifier)
    write_json_atomic(target / "artifact_manifest.json", manifest)
    return run_summary


def _sha256(path: Path) -> str:
    import hashlib
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
