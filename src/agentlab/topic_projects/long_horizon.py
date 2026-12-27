"""Long-horizon checkpoint recovery, retry behavior and idempotent replay."""
from __future__ import annotations
from .common import step, workflow, work_dir, workspace_file, workspace_reference


def build():
    def checkpoint(ctx):
        from ..reliability import SQLiteCheckpointStore
        store = SQLiteCheckpointStore(work_dir(ctx) / "long_horizon.sqlite3")
        store.mark("workflow-42", "plan", {"approved": True, "completed_units": 0})
        store.mark("workflow-42", "unit-1", {"completed_units": 1, "artifact": "part-1.json"})
        recovered = SQLiteCheckpointStore(work_dir(ctx) / "long_horizon.sqlite3").load("workflow-42", "unit-1")
        return {"recovered": recovered, "checkpoint_path": workspace_reference(ctx, work_dir(ctx) / "long_horizon.sqlite3")}
    def retry_and_dedupe(ctx):
        from ..reliability import SQLiteIdempotencyLedger, RetryPolicy, retry_with_policy
        ledger = SQLiteIdempotencyLedger(workspace_file(ctx, ctx.output("checkpoint")["checkpoint_path"]))
        calls = {"count": 0}
        def unstable():
            calls["count"] += 1
            if calls["count"] < 2:
                raise OSError("transient fixture failure")
            return {"external_reference": "simulated-effect-001"}
        policy = RetryPolicy(max_attempts=3, base_delay_seconds=0, max_delay_seconds=0)
        recovered = retry_with_policy(unstable, policy)
        first = ledger.run_once("effect-001", lambda: recovered)
        second = ledger.run_once("effect-001", lambda: {"external_reference": "should-not-run"})
        return {"attempts": calls["count"], "first": first, "replayed": second, "same_result": first == second}
    def verify(ctx):
        checkpoint, retry = ctx.output("checkpoint"), ctx.output("retry_and_dedupe")
        passed = checkpoint["recovered"]["completed_units"] == 1 and retry["attempts"] == 2 and retry["same_result"]
        return {"passed": passed, "criteria": {"checkpoint_recovered": checkpoint["recovered"]["completed_units"] == 1, "transient_retry": retry["attempts"] == 2, "idempotent_replay": retry["same_result"]}}
    return workflow("long-horizon-checkpoint-retry-replay", step("checkpoint", checkpoint), step("retry_and_dedupe", retry_and_dedupe, depends_on=("checkpoint",)), step("verify", verify, depends_on=("retry_and_dedupe",)))
