"""Cross-session episodic recall, durable restart, and reviewed memory promotion."""
from __future__ import annotations
from .common import step, workflow, work_dir, workspace_file, workspace_reference


def build():
    def write_episodes(ctx):
        from ..memory import PersistentMemory
        memory = PersistentMemory(work_dir(ctx) / "agent_memory.sqlite3")
        memory.add("session-alpha", "Customer prefers concise project updates.", kind="episode", metadata={"source": "conversation", "tenant": "demo"})
        memory.add("session-beta", "Customer prefers concise project updates.", kind="episode", metadata={"source": "conversation", "tenant": "demo"})
        memory.add("session-alpha", "Project Atlas release target is 2027-02-15.", kind="episode", metadata={"source": "project-record"})
        memory.checkpoint()
        return {"database": workspace_reference(ctx, work_dir(ctx) / "agent_memory.sqlite3"), "records_written": 3}
    def recover(ctx):
        from ..memory import PersistentMemory
        reopened = PersistentMemory(workspace_file(ctx, ctx.output("write_episodes")["database"]))
        records = reopened.all_sessions(kind="episode")
        return {"recovered_records": len(records), "session_ids": sorted({row.session_id for row in records}),
                "cross_session_fact_candidates": [row.content for row in records if "concise project updates" in row.content]}
    def distill(ctx):
        from ..memory import PersistentMemory
        from ..distillation import distill_repeated_patterns
        memory = PersistentMemory(workspace_file(ctx, ctx.output("write_episodes")["database"]))
        facts = distill_repeated_patterns(memory, minimum_frequency=2, session_ids={"session-alpha", "session-beta"})
        return {"candidate_count": len(facts), "candidates": [{"text": f.text, "source_record_ids": list(f.source_record_ids), "confidence": f.confidence, "requires_human_review": f.requires_human_review} for f in facts]}
    def verify(ctx):
        recovered, candidates = ctx.output("recover"), ctx.output("distill")
        passed = recovered["recovered_records"] == 3 and len(recovered["session_ids"]) == 2 and candidates["candidate_count"] == 1 and candidates["candidates"][0]["requires_human_review"]
        return {"passed": bool(passed), "criteria": {"restart_recovery": recovered["recovered_records"] == 3, "cross_session_scope": len(recovered["session_ids"]) == 2, "human_review_gate": candidates["candidate_count"] == 1}}
    return workflow("persistent-agent-memory", step("write_episodes", write_episodes),
        step("recover", recover, depends_on=("write_episodes",)), step("distill", distill, depends_on=("recover",)),
        step("verify", verify, depends_on=("distill",)))
