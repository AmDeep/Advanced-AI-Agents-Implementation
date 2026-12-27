"""Parallel specialist workflow with synthesis and independent consistency checks."""
from __future__ import annotations
from .common import step, workflow


def build():
    def plan(ctx):
        return {"objective": "Evaluate a fictional payment-service incident", "workstreams": ["impact", "technical", "communications"], "parallelism": 3}
    def impact(ctx):
        return {"agent": "impact-analyst", "affected_users": 120, "severity": "high", "evidence": ["error-rate 18%", "checkout failures"]}
    def technical(ctx):
        return {"agent": "technical-analyst", "hypothesis": "database connection pool exhaustion", "confidence": 0.78, "checks": ["connection saturation", "pool wait time"]}
    def communications(ctx):
        return {"agent": "communications-analyst", "customer_message": "We are investigating checkout delays.", "avoid_claims": ["root cause confirmed", "all clear"]}
    def synthesize(ctx):
        p, t, c = ctx.output("impact"), ctx.output("technical"), ctx.output("communications")
        return {"severity": p["severity"], "recommended_actions": ["scale connection pool after verification", "monitor checkout error rate", "publish status update"], "root_cause_status": "hypothesis_only", "owners": [p["agent"], t["agent"], c["agent"]]}
    def verify(ctx):
        result = ctx.output("synthesize")
        passed = result["root_cause_status"] == "hypothesis_only" and len(result["recommended_actions"]) == 3 and len(result["owners"]) == 3
        return {"passed": passed, "criteria": {"no_unverified_root_cause": passed, "all_specialists_contributed": len(result["owners"]) == 3}}
    return workflow("agent-swarm-incident-triage",
        step("plan", plan, description="decompose objective and assign specialists"),
        step("impact", impact, depends_on=("plan",), description="parallel impact analysis"),
        step("technical", technical, depends_on=("plan",), description="parallel technical hypothesis analysis"),
        step("communications", communications, depends_on=("plan",), description="parallel customer communication analysis"),
        step("synthesize", synthesize, depends_on=("impact", "technical", "communications"), description="reconcile specialist outputs"),
        step("verify", verify, depends_on=("synthesize",), description="verify synthesis guardrails"), parallel=3)
