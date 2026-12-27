"""Bounded observe-plan-act-verify browser agent."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any

from .models import BrowserAction, BrowserTask
from .policy import BrowserActionPolicy
from .session import PlaywrightBrowserSession


class BrowserTaskAgent:
    def __init__(self, policy: BrowserActionPolicy | None = None, *, executable_path: str | None = None) -> None:
        self.policy = policy or BrowserActionPolicy()
        self.executable_path = executable_path

    def run(self, task: BrowserTask, *, output_dir: str | Path) -> dict[str, Any]:
        """Execute a bounded task and always seal a success/failure evidence bundle."""
        from ..software_factory.artifacts import ArtifactManifest

        output = Path(output_dir).resolve()
        output.mkdir(parents=True, exist_ok=True)
        if any(output.iterdir()):
            raise FileExistsError(f"browser CUA output directory must be empty: {output}")
        if task.max_actions > self.policy.max_action_count or len(task.actions) > self.policy.max_action_count:
            raise ValueError("task action budget exceeds browser policy")

        started = time.perf_counter()
        events: list[dict[str, Any]] = []
        observations: list[dict[str, Any]] = []
        actions: list[dict[str, Any]] = []
        status = "failed"
        error: dict[str, str] | None = None
        runtime_metadata: dict[str, Any] = {
            "browser": "chromium", "context_is_ephemeral": True,
            "storage_state_counts": {"cookies": 0, "origins": 0},
            "network_denials": [], "external_network_enabled": False, "privacy_redactions": 0,
        }
        current = None

        with PlaywrightBrowserSession(self.policy, executable_path=self.executable_path) as session:
            try:
                current = session.open_html(task.html_fixture)
                observations.append(current.to_dict())
                session.screenshot(output / "screenshots" / "01-initial.png")
                self._event(events, "observed", {"sequence": current.sequence, "dom_sha256": current.dom_sha256})
                for action_index, action in enumerate(task.actions, start=1):
                    if task.success_text in current.visible_text:
                        break
                    if len(events) + 3 > task.max_steps:
                        raise RuntimeError("task step budget exhausted before action, observation and verification")
                    result = session.execute(action, used_actions=len(actions))
                    safe_action = action.to_dict()
                    action_record = {**safe_action, **result}
                    actions.append(action_record)
                    self._event(events, "action-executed", {"action": safe_action, "result": result})
                    current = session.observe()
                    observations.append(current.to_dict())
                    session.screenshot(output / "screenshots" / f"{action_index + 1:02d}-after-action.png")
                    self._event(events, "observed", {"sequence": current.sequence, "dom_sha256": current.dom_sha256})
                status = "completed" if current is not None and task.success_text in current.visible_text else "failed"
                self._event(events, "postcondition-checked", {"passed": status == "completed", "success_text": task.success_text})
            except Exception as exc:
                status = "failed"
                safe_message, _ = session.redactor.redact(str(exc))
                error = {"type": type(exc).__name__, "message": safe_message[:500]}
                self._event(events, "run-failed", {"error_type": error["type"], "message": error["message"]})
                if current is not None:
                    try:
                        session.screenshot(output / "screenshots" / "failure-state.png")
                    except Exception:
                        self._event(events, "failure-screenshot-unavailable", {})
            finally:
                runtime_metadata = {
                    "browser": "chromium", "context_is_ephemeral": True,
                    "storage_state_counts": session.storage_state(),
                    "network_denials": list(session.network_denials),
                    "external_network_enabled": not self.policy.block_all_network_requests,
                    "privacy_redactions": sum(item["redactions_count"] for item in observations),
                }

        (output / "task.json").write_text(json.dumps({
            "task_id": task.task_id, "goal": task.goal, "fixture": task.html_fixture.name,
            "actions": [action.to_dict() for action in task.actions],
            "max_actions": task.max_actions, "max_steps": task.max_steps,
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (output / "observations.json").write_text(json.dumps(observations, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (output / "actions.json").write_text(json.dumps(actions, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (output / "runtime.json").write_text(json.dumps(runtime_metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self._write_jsonl(output / "trajectory.jsonl", events)
        result = {
            "schema_version": "1.0", "task_id": task.task_id, "status": status,
            "goal": task.goal,
            "initial_observation_sha256": observations[0]["dom_sha256"] if observations else None,
            "final_observation_sha256": observations[-1]["dom_sha256"] if observations else None,
            "action_count": len(actions), "observation_count": len(observations),
            "postcondition_passed": status == "completed", "runtime": runtime_metadata,
            "error": error, "duration_ms": round((time.perf_counter() - started) * 1000, 3),
            "safety_boundary": "Local HTML fixture, ephemeral browser context, network requests denied, semantic action allowlist; not a hardened OS sandbox.",
        }
        result_path = output / "result.json"
        result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = ArtifactManifest.build(output)
        result["artifact_count"] = manifest["artifact_count"]
        result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        manifest = ArtifactManifest.build(output)
        (output / "artifact_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return result

    @staticmethod
    def _event(events: list[dict[str, Any]], event_type: str, payload: dict[str, Any]) -> None:
        events.append({"sequence": len(events) + 1, "occurred_at": datetime.now(timezone.utc).isoformat(),
                       "event_type": event_type, "payload": payload})

    @staticmethod
    def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
