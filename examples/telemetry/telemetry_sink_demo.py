from __future__ import annotations

import argparse
from pathlib import Path
import json

from agentlab.engine import (
    JsonlEventSink, MemoryEventSink, RetryPolicy, SQLiteEventJournal,
    StepDefinition, WorkflowDefinition, WorkflowEngine,
)
from agentlab.observability import build_artifact_manifest, write_json_atomic


class IntermittentCollector:
    """Intentionally broken sink used to demonstrate fail-open telemetry."""
    def publish(self, event):
        raise OSError("simulated collector outage")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="reports/telemetry-demo")
    args = parser.parse_args()
    target = Path(args.output_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise SystemExit(f"output directory must be empty: {target}")

    journal = SQLiteEventJournal(target / "journal.sqlite3")
    memory = MemoryEventSink()
    jsonl = JsonlEventSink(target / "events.jsonl")
    engine = WorkflowEngine(journal, telemetry_sinks=(memory, jsonl, IntermittentCollector()))
    workflow = WorkflowDefinition("telemetry-example", "1.0", (
        StepDefinition("validate", lambda context: {"accepted": True}),
        StepDefinition("process", lambda context: {"processed_records": 4}, ("validate",),
                       retry=RetryPolicy(max_attempts=2)),
        StepDefinition("summarize", lambda context: {"status": "completed"}, ("process",)),
    ))
    result = engine.run(workflow, {"sample": "synthetic"}, workflow_id="telemetry-example-001")
    verification = journal.verify(result.workflow_id)
    summary = {
        "status": result.status,
        "workflow_id": result.workflow_id,
        "completed_steps": list(result.completed_steps),
        "journal_event_count": result.event_count,
        "journal_hash_chain_valid": verification["valid"],
        "memory_sink_records": len(memory.records),
        "jsonl_sink_records": len((target / "events.jsonl").read_text(encoding="utf-8").splitlines()),
        "telemetry_failures": len(engine.telemetry_failures),
        "expected_telemetry_failures": True,
    }
    write_json_atomic(target / "run_summary.json", summary)
    write_json_atomic(target / "telemetry_failures.json", [failure.__dict__ for failure in engine.telemetry_failures])
    files = [path for path in target.rglob("*") if path.is_file() and path.name != "artifact_manifest.json"]
    write_json_atomic(target / "artifact_manifest.json",
                      build_artifact_manifest(target, files, run_id=result.workflow_id))
    print(json.dumps(summary, indent=2))
    return 0 if result.status == "completed" and verification["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
