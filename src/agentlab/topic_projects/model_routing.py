"""Capability-, latency- and cost-aware provider selection with a measurable ledger."""
from __future__ import annotations
from .common import step, workflow


def build():
    def route(ctx):
        from ..routing import ModelProfile, ModelRouter
        from ..runtime import DeterministicProvider, Message
        profiles = [
            ModelProfile("local-small", DeterministicProvider("local-small"), frozenset({"general"}), 0, 0, 30, 2048),
            ModelProfile("reasoning-reference", DeterministicProvider("reasoning-reference"), frozenset({"general", "reasoning"}), 0.2, 0.4, 80, 8192),
        ]
        router = ModelRouter(profiles, max_cost_usd=0.01)
        completion, decision = router.complete("prove and verify routing policy", [Message("user", "Check service health and cite verified evidence.")], max_output_tokens=120, required_capabilities={"reasoning"})
        return {"selected_model": decision.selected_model, "estimated_cost_usd": decision.estimated_cost_usd,
                "estimated_input_tokens": decision.estimated_input_tokens, "max_output_tokens": decision.max_output_tokens,
                "required_capabilities": list(decision.required_capabilities), "response": completion.text}
    def fallback_policy(ctx):
        from ..engine.providers import BudgetedProvider, CircuitBreakerProvider
        from ..runtime import DeterministicProvider, Message
        provider = BudgetedProvider(CircuitBreakerProvider(DeterministicProvider("fallback-local")), token_budget=300)
        completion = provider.complete([Message("user", "Hello, router fallback.")], max_tokens=50)
        return {"provider": completion.provider, "usage": provider.usage(), "fallback_response": completion.text}
    def verify(ctx):
        route, fallback = ctx.output("route"), ctx.output("fallback_policy")
        passed = route["selected_model"] == "reasoning-reference" and fallback["usage"]["total_tokens"] <= 300
        return {"passed": passed, "criteria": {"capability_match": "reasoning" in route["required_capabilities"], "cost_within_ceiling": route["estimated_cost_usd"] <= 0.01, "fallback_budgeted": fallback["usage"]["total_tokens"] <= 300}}
    return workflow("model-token-routing-budgeted-fallback", step("route", route), step("fallback_policy", fallback_policy, depends_on=("route",)), step("verify", verify, depends_on=("fallback_policy",)))
