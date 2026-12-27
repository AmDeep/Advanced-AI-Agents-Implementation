"""Agent harness run with explicit tool policy, token budget and redacted telemetry."""
from __future__ import annotations
from .common import step, workflow


def build():
    def configure(ctx):
        from ..runtime import DeterministicProvider
        from ..harness import AgentHarness
        harness = AgentHarness(DeterministicProvider(), token_budget=400)
        response = harness.run("You are a careful operations assistant.", "Plan a bounded incident review.", max_output_tokens=80)
        return {"response": response.text, "spent_tokens": harness.spent_tokens,
                "remaining_tokens": harness.remaining_tokens, "trace": harness.trace.events}
    def guarded_tool(ctx):
        from ..tools import RiskLevel, ToolSpec, ToolPolicy, ToolRegistry
        registry = ToolRegistry(ToolPolicy(allowed_tools={"get_status"}))
        registry.register(ToolSpec("get_status", "Read status", ("service",), {"service": str}, RiskLevel.LOW,
                                   lambda service: {"service": service, "status": "degraded"}))
        allowed = registry.execute("get_status", {"service": "checkout"})
        denied = registry.execute("restart_service", {"service": "checkout"})
        return {"allowed": {"ok": allowed.ok, "output": allowed.output}, "unknown_tool_denied": not denied.ok}
    def verify(ctx):
        model, tools = ctx.output("configure"), ctx.output("guarded_tool")
        passed = model["spent_tokens"] <= 400 and tools["allowed"]["ok"] and tools["unknown_tool_denied"]
        return {"passed": passed, "criteria": {"budget_enforced": model["spent_tokens"] <= 400, "tool_allowlist": tools["allowed"]["ok"] and tools["unknown_tool_denied"], "telemetry_recorded": len(model["trace"]) >= 2}}
    return workflow("agent-harness-policy-and-observability", step("configure", configure), step("guarded_tool", guarded_tool), step("verify", verify, depends_on=("configure", "guarded_tool")), parallel=2)
