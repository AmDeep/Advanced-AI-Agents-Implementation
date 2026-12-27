"""Evidence-aware context assembly with protected policy, token budgets and omission log."""
from __future__ import annotations
from .common import step, workflow


def build():
    def assemble(ctx):
        from ..context import ContextItem, ContextManager
        items = [ContextItem("policy", "Never perform destructive actions without approval.", priority=100, protected=True, category="policy"),
                 ContextItem("task", "Investigate a payment failure and report verified evidence.", priority=95, protected=True, category="task"),
                 ContextItem("log-1", "Gateway returned 502 for 18 percent of requests.", priority=90, category="evidence"),
                 ContextItem("history-1", "A previous deployment changed connection pool size.", priority=60, category="history"),
                 ContextItem("noise-1", "Unrelated marketing copy and old meeting notes.", priority=5, category="noise"),
                 ContextItem("secret-1", "Do not include credentials in the model context.", priority=99, protected=True, category="security")]
        result = ContextManager().compact(items, token_budget=70)
        return {"included_ids": list(result.included_ids), "omitted_ids": list(result.omitted_ids),
                "estimated_tokens": result.estimated_tokens, "budget": result.budget, "text": result.text}
    def verify(ctx):
        result = ctx.output("assemble")
        passed = {"policy", "task", "secret-1"}.issubset(set(result["included_ids"])) and result["estimated_tokens"] <= result["budget"] and "noise-1" in result["omitted_ids"]
        return {"passed": passed, "criteria": {"protected_items_retained": {"policy", "task", "secret-1"}.issubset(set(result["included_ids"])), "budget_respected": result["estimated_tokens"] <= result["budget"], "low_priority_dropped": "noise-1" in result["omitted_ids"]}}
    return workflow("context-engineering-evidence-compaction", step("assemble", assemble), step("verify", verify, depends_on=("assemble",)))
