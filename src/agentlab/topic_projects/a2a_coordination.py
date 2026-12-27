"""Durable capability discovery, task lifecycle, artifact recovery and message delivery."""
from __future__ import annotations
from .common import step, workflow, work_dir, workspace_file, workspace_reference


def build():
    def discover(ctx):
        from ..a2a import AgentDescriptor, LocalA2AStore
        store = LocalA2AStore(work_dir(ctx) / "a2a.sqlite3")
        store.register_agent(AgentDescriptor("risk-reviewer", "Risk Reviewer", "Reviews risky changes", "local://risk-reviewer", ("risk-review", "policy-check")))
        found = store.discover("risk-review")
        if not found:
            raise AssertionError("risk-reviewer not discoverable")
        return {"agent_ids": [agent.agent_id for agent in found], "database": workspace_reference(ctx, work_dir(ctx) / "a2a.sqlite3")}
    def execute_task(ctx):
        from ..a2a import LocalA2AStore
        store = LocalA2AStore(workspace_file(ctx, ctx.output("discover")["database"]))
        task = store.create_task("task-001", "context-001", {"role": "user", "text": "Review a proposed deployment"})
        task = store.transition_task(task.task_id, "working", expected_revision=task.revision)
        task = store.add_artifact(task.task_id, "artifact-001", "review.json", "application/json", {"risk": "medium", "recommendation": "stage rollout"})
        task = store.transition_task(task.task_id, "completed")
        return {"task_id": task.task_id, "context_id": task.context_id, "state": task.state, "revision": task.revision,
                "artifact_count": len(task.artifacts), "database": ctx.output("discover")["database"]}
    def recover_and_deliver(ctx):
        from ..a2a import LocalA2AStore
        from ..memory import PersistentMemory
        path = ctx.output("execute_task")["database"]
        store = LocalA2AStore(workspace_file(ctx, path))
        task = store.get_task("task-001")
        memory = PersistentMemory(workspace_file(ctx, path))
        queued = memory.enqueue_message("msg-001", "planner", "risk-reviewer", {"task_id": "task-001"})
        claimed = memory.claim_messages("risk-reviewer", "worker-1", limit=1)
        acknowledged = bool(claimed) and memory.acknowledge("msg-001", "worker-1")
        return {"recovered_state": task.state if task else None, "artifact_count": len(task.artifacts) if task else 0,
                "message_inserted": queued, "message_acknowledged": acknowledged, "message_status": memory.message_status("msg-001")}
    def verify(ctx):
        task, recovery = ctx.output("execute_task"), ctx.output("recover_and_deliver")
        passed = task["state"] == "completed" and task["artifact_count"] == 1 and recovery["recovered_state"] == "completed" and recovery["message_acknowledged"]
        return {"passed": passed, "criteria": {"capability_discovery": bool(ctx.output("discover")["agent_ids"]), "task_lifecycle": task["state"] == "completed", "artifact_durable": recovery["artifact_count"] == 1, "message_ack": recovery["message_acknowledged"]},
                "runtime_boundary": "Local study adapter; not official A2A wire-protocol conformance."}
    return workflow("cross-session-a2a-task-coordination", step("discover", discover), step("execute_task", execute_task, depends_on=("discover",)), step("recover_and_deliver", recover_and_deliver, depends_on=("execute_task",)), step("verify", verify, depends_on=("recover_and_deliver",)))
