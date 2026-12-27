"""Episode clustering, provenance extraction and explicit semantic-memory approval."""
from __future__ import annotations
from .common import step, workflow, work_dir, workspace_file, workspace_reference


def build():
    def collect(ctx):
        from ..memory import PersistentMemory
        memory = PersistentMemory(work_dir(ctx) / "distillation.sqlite3")
        for session in ("s1", "s2", "s3"):
            memory.add(session, "Always validate invoice currency before reconciliation.", kind="episode", metadata={"source": f"{session}:ticket"})
        memory.add("s1", "One invoice was delayed because its source file was malformed.", kind="episode")
        return {"database": workspace_reference(ctx, work_dir(ctx) / "distillation.sqlite3"), "episode_count": 4}
    def distill(ctx):
        from ..memory import PersistentMemory
        from ..distillation import distill_repeated_patterns
        memory = PersistentMemory(workspace_file(ctx, ctx.output("collect")["database"]))
        facts = distill_repeated_patterns(memory, minimum_frequency=3, session_ids={"s1", "s2", "s3"})
        return {"facts": [{"text": item.text, "sources": list(item.source_record_ids), "confidence": item.confidence, "requires_human_review": item.requires_human_review} for item in facts]}
    def approve(ctx):
        from ..memory import PersistentMemory
        from ..distillation import DistilledFact, promote_distilled_fact
        facts = ctx.output("distill")["facts"]
        memory = PersistentMemory(workspace_file(ctx, ctx.output("collect")["database"]))
        if not facts:
            return {"promoted": False, "reason": "no repeated fact"}
        item = facts[0]
        fact = DistilledFact(item["text"], tuple(item["sources"]), item["confidence"], True)
        record_id = promote_distilled_fact(memory, fact, approved_by="portfolio-reviewer")
        return {"promoted": True, "semantic_record_id": record_id, "semantic_records": len(memory.all_sessions(kind="semantic"))}
    def verify(ctx):
        result = ctx.output("approve")
        passed = result["promoted"] and result["semantic_records"] == 1
        return {"passed": passed, "criteria": {"human_approval_recorded": result["promoted"], "semantic_record_persisted": result["semantic_records"] == 1}}
    return workflow("self-improving-memory-distillation", step("collect", collect), step("distill", distill, depends_on=("collect",)), step("approve", approve, depends_on=("distill",)), step("verify", verify, depends_on=("approve",)))
