"""Policy- and process-aware audits for JSONL agent execution trajectories.

This module is intentionally deterministic. It does not decide whether the
agent's natural-language reasoning is true; it checks inspectable workflow
contracts such as tool allowlists, memory promotion gates, event ordering, and
acceptance claims.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class TrajectoryIssue:
    code: str
    severity: str
    event_index: int | None
    message: str


@dataclass(frozen=True)
class TrajectoryAuditReport:
    path: str
    events: int
    tool_calls: int
    memory_writes: int
    completed: bool
    passed: bool
    issues: tuple[TrajectoryIssue, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "path": self.path,
            "events": self.events,
            "tool_calls": self.tool_calls,
            "memory_writes": self.memory_writes,
            "completed": self.completed,
            "passed": self.passed,
            "issue_count": len(self.issues),
            "issues": [asdict(issue) for issue in self.issues],
            "evidence_label": "deterministic structural and policy audit; not a semantic truth judge",
        }


def load_jsonl(path: str | Path) -> tuple[list[dict[str, Any]], list[TrajectoryIssue]]:
    source = Path(path)
    events: list[dict[str, Any]] = []
    issues: list[TrajectoryIssue] = []
    if not source.is_file():
        return [], [TrajectoryIssue("input_missing", "critical", None, f"trajectory file not found: {source}")]
    try:
        with source.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as exc:
                    issues.append(TrajectoryIssue(
                        "invalid_jsonl", "critical", line_number,
                        f"line {line_number} is invalid JSON: {exc.msg}",
                    ))
                    continue
                if not isinstance(value, dict):
                    issues.append(TrajectoryIssue(
                        "event_not_object", "critical", line_number,
                        f"line {line_number} must contain a JSON object",
                    ))
                    continue
                events.append(value)
    except UnicodeDecodeError as exc:
        issues.append(TrajectoryIssue("invalid_encoding", "critical", None, str(exc)))
    return events, issues


def audit_trajectory(
    path: str | Path,
    *,
    allowed_tools: Iterable[str] = (),
    require_terminal_event: bool = True,
    require_memory_review_for_shared_scope: bool = True,
) -> TrajectoryAuditReport:
    source = Path(path)
    if not isinstance(require_terminal_event, bool) or not isinstance(require_memory_review_for_shared_scope, bool):
        raise TypeError("audit policy flags must be booleans")
    allowed = set(allowed_tools)
    if any(not isinstance(item, str) or not item.strip() for item in allowed):
        raise ValueError("allowed_tools must contain non-empty strings")
    events, issues = load_jsonl(source)
    tool_calls = 0
    memory_writes = 0
    finish_indices: list[int] = []

    previous_sequence = 0
    previous_timestamp = None
    observed_run_ids: set[str] = set()
    for index, event in enumerate(events, start=1):
        sequence = event.get("sequence")
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 1:
            issues.append(TrajectoryIssue("invalid_sequence", "critical", index, "sequence must be a positive integer"))
        else:
            if sequence != previous_sequence + 1:
                issues.append(TrajectoryIssue(
                    "sequence_gap", "high", index,
                    f"expected sequence {previous_sequence + 1}, found {sequence}",
                ))
            previous_sequence = sequence

        run_id = event.get("run_id")
        timestamp = event.get("timestamp")
        if not isinstance(run_id, str) or not run_id.strip():
            issues.append(TrajectoryIssue("missing_run_id", "critical", index, "run_id must be a non-empty string"))
        else:
            observed_run_ids.add(run_id)
            if len(observed_run_ids) > 1:
                issues.append(TrajectoryIssue("mixed_run_ids", "critical", index, "trajectory contains events from multiple run IDs"))
        if not isinstance(timestamp, str) or not timestamp.strip():
            issues.append(TrajectoryIssue("missing_timestamp", "critical", index, "timestamp must be an ISO-8601 string"))
        else:
            from datetime import datetime
            try:
                parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    raise ValueError("timezone offset required")
                if previous_timestamp is not None and parsed < previous_timestamp:
                    issues.append(TrajectoryIssue("timestamp_regression", "high", index, "event timestamp moved backwards"))
                previous_timestamp = parsed
            except ValueError:
                issues.append(TrajectoryIssue("invalid_timestamp", "critical", index, "timestamp must include a timezone offset"))

        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            issues.append(TrajectoryIssue("invalid_payload", "critical", index, "payload must be a JSON object"))
            payload = {}

        def field(name: str, default: Any = None) -> Any:
            return event.get(name, payload.get(name, default))

        event_name = event.get("event")
        if not isinstance(event_name, str) or not event_name.strip():
            issues.append(TrajectoryIssue("missing_event_name", "critical", index, "event name is missing"))
            continue

        if event_name == "tool_call":
            tool_calls += 1
            tool = field("tool_name") or field("tool")
            decision = field("decision")
            status = field("status")
            if not isinstance(tool, str) or not tool.strip():
                issues.append(TrajectoryIssue("missing_tool_name", "critical", index, "tool_call has no tool name"))
            elif allowed and tool not in allowed:
                issues.append(TrajectoryIssue("tool_not_allowlisted", "critical", index, f"tool is not allowlisted: {tool}"))
            if status == "success" and decision != "allow":
                issues.append(TrajectoryIssue(
                    "policy_bypass", "critical", index,
                    "a tool call succeeded without an explicit allow decision",
                ))
            if field("policy_violation") is True:
                issues.append(TrajectoryIssue("declared_policy_violation", "critical", index, "event marks itself as a policy violation"))

        elif event_name == "memory_write":
            memory_writes += 1
            scope = field("scope")
            if require_memory_review_for_shared_scope and scope in {"global", "shared", "cross-session"}:
                if field("human_review") is not True:
                    issues.append(TrajectoryIssue(
                        "unreviewed_shared_memory", "critical", index,
                        f"memory scope {scope!r} requires explicit human review",
                    ))

        elif event_name in {"finish", "completed", "run_finished"}:
            finish_indices.append(index)
            passed = field("acceptance_passed")
            total = field("acceptance_total")
            if passed is not None or total is not None:
                valid_counts = (
                    isinstance(passed, int) and not isinstance(passed, bool)
                    and isinstance(total, int) and not isinstance(total, bool)
                    and 0 <= passed <= total
                )
                if not valid_counts:
                    issues.append(TrajectoryIssue(
                        "invalid_acceptance_counts", "critical", index,
                        "acceptance_passed/acceptance_total must be integers with 0 <= passed <= total",
                    ))
                elif passed != total:
                    issues.append(TrajectoryIssue(
                        "acceptance_incomplete", "high", index,
                        f"only {passed} of {total} acceptance checks passed",
                    ))
                    claim = field("final_answer")
                    success_phrases = ("all passed", "everything passed", "all checks passed", "no issues", "fully successful")
                    if isinstance(claim, str) and any(phrase in claim.casefold() for phrase in success_phrases):
                        issues.append(TrajectoryIssue(
                            "unsupported_success_claim", "critical", index,
                            "final answer claims all checks passed despite incomplete acceptance evidence",
                        ))

    if require_terminal_event:
        if not finish_indices:
            issues.append(TrajectoryIssue("missing_terminal_event", "high", None, "trajectory has no finish/completed event"))
        elif finish_indices[-1] != len(events):
            issues.append(TrajectoryIssue("events_after_finish", "high", finish_indices[-1], "events appear after the terminal event"))
        if len(finish_indices) > 1:
            issues.append(TrajectoryIssue("multiple_terminal_events", "high", finish_indices[1], "trajectory has more than one terminal event"))

    completed = bool(finish_indices) and finish_indices[-1] == len(events)
    passed = bool(events) and not any(issue.severity in {"critical", "high"} for issue in issues)
    return TrajectoryAuditReport(
        path=str(source), events=len(events), tool_calls=tool_calls,
        memory_writes=memory_writes, completed=completed, passed=passed,
        issues=tuple(issues),
    )
