from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agentlab.a2a import AgentDescriptor, LocalA2AStore, TERMINAL_STATES


class LocalA2ALifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "coordination.sqlite3"
        self.store = LocalA2AStore(self.db_path)

    def descriptor(self, agent_id: str = "agent-1", *capabilities: str) -> AgentDescriptor:
        return AgentDescriptor(
            agent_id=agent_id, name="Example Agent", description="Fixture agent",
            endpoint=f"local://{agent_id}", capabilities=capabilities or ("research",),
        )

    def test_capability_discovery_is_deterministic_and_persistent(self) -> None:
        self.store.register_agent(self.descriptor("agent-b", "research", "summarize"))
        self.store.register_agent(self.descriptor("agent-a", "research"))
        reopened = LocalA2AStore(self.db_path)
        results = reopened.discover("research")
        self.assertEqual([item.agent_id for item in results], ["agent-a", "agent-b"])
        self.assertEqual(reopened.discover("not-present"), [])

    def test_descriptor_rejects_empty_and_duplicate_capabilities(self) -> None:
        with self.assertRaises(ValueError):
            self.descriptor("agent-empty", "")
        with self.assertRaises(ValueError):
            self.descriptor("agent-dup", "research", "research")

    def test_descriptor_rejects_unknown_fields(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown"):
            AgentDescriptor.from_dict({
                "agent_id": "agent-1", "name": "x", "description": "y",
                "endpoint": "local://x", "capabilities": ["research"], "is_admin": True,
            })

    def test_task_lifecycle_artifact_and_context_survive_reopen(self) -> None:
        task = self.store.create_task("task-1", "context-1", {"text": "inspect"})
        self.assertEqual(task.state, "submitted")
        self.assertEqual(task.revision, 0)
        self.store.transition_task("task-1", "working", message="started", expected_revision=0)
        self.store.add_artifact("task-1", "artifact-1", "summary.json", "application/json", {"ok": True})
        completed = self.store.transition_task("task-1", "completed", message="done", expected_revision=2)
        reopened = LocalA2AStore(self.db_path)
        recovered = reopened.get_task("task-1")
        self.assertIsNotNone(recovered)
        assert recovered is not None
        self.assertEqual(recovered.state, "completed")
        self.assertEqual(recovered.revision, 3)
        self.assertEqual(recovered.artifacts[0]["content"], {"ok": True})
        self.assertEqual([e["state"] for e in recovered.history], ["submitted", "working", "completed"])
        self.assertEqual([t.task_id for t in reopened.list_context_tasks("context-1")], ["task-1"])
        self.assertIn(completed.state, TERMINAL_STATES)

    def test_interrupted_task_can_resume(self) -> None:
        self.store.create_task("task-2", "context-2", {"text": "need more info"})
        self.store.transition_task("task-2", "working")
        paused = self.store.transition_task("task-2", "input-required", message="provide region")
        self.assertEqual(paused.state, "input-required")
        resumed = self.store.transition_task("task-2", "working", message="region supplied")
        self.assertEqual(resumed.state, "working")

    def test_auth_required_can_resume_or_be_rejected(self) -> None:
        self.store.create_task("task-3", "context-3", {"text": "restricted"})
        self.store.transition_task("task-3", "auth-required")
        self.assertEqual(self.store.transition_task("task-3", "working").state, "working")
        self.store.create_task("task-4", "context-4", {"text": "restricted"})
        self.store.transition_task("task-4", "auth-required")
        self.assertEqual(self.store.transition_task("task-4", "rejected").state, "rejected")

    def test_terminal_state_cannot_be_reopened(self) -> None:
        self.store.create_task("task-5", "context-5", {"text": "x"})
        self.store.transition_task("task-5", "rejected")
        with self.assertRaisesRegex(ValueError, "invalid task transition"):
            self.store.transition_task("task-5", "working")

    def test_stale_revision_is_rejected(self) -> None:
        self.store.create_task("task-6", "context-6", {"text": "x"})
        self.store.transition_task("task-6", "working")
        with self.assertRaisesRegex(RuntimeError, "stale task revision"):
            self.store.transition_task("task-6", "completed", expected_revision=0)

    def test_invalid_state_and_missing_task_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported task state"):
            self.store.create_task("task-7", "context-7", {"text": "x"})
            self.store.transition_task("task-7", "mystery")
        with self.assertRaises(KeyError):
            self.store.transition_task("not-found", "working")

    def test_duplicate_task_id_is_rejected(self) -> None:
        self.store.create_task("task-8", "context-8", {"text": "x"})
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.store.create_task("task-8", "context-other", {"text": "different"})

    def test_artifact_only_attaches_while_task_is_working(self) -> None:
        self.store.create_task("task-9", "context-9", {"text": "x"})
        with self.assertRaisesRegex(ValueError, "while a task is working"):
            self.store.add_artifact("task-9", "artifact-9", "x.json", "application/json", {})
        self.store.transition_task("task-9", "working")
        self.store.transition_task("task-9", "completed")
        with self.assertRaisesRegex(ValueError, "while a task is working"):
            self.store.add_artifact("task-9", "artifact-9", "x.json", "application/json", {})

    def test_artifact_idempotency_and_conflict(self) -> None:
        self.store.create_task("task-10", "context-10", {"text": "x"})
        self.store.transition_task("task-10", "working")
        first = self.store.add_artifact("task-10", "artifact-10", "x.json", "application/json", {"n": 1})
        second = self.store.add_artifact("task-10", "artifact-10", "x.json", "application/json", {"n": 1})
        self.assertEqual(len(first.artifacts), 1)
        self.assertEqual(len(second.artifacts), 1)
        with self.assertRaisesRegex(ValueError, "reused with different content"):
            self.store.add_artifact("task-10", "artifact-10", "x.json", "application/json", {"n": 2})

    def test_non_finite_json_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "JSON-serializable"):
            self.store.create_task("task-11", "context-11", {"metric": float("nan")})


if __name__ == "__main__":
    unittest.main()
