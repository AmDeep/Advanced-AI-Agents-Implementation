"""Observe-plan-act-verify computer-use workflow on a constrained mock desktop."""
from __future__ import annotations
from .common import step, workflow


def build():
    def observe(ctx):
        from ..cua import MockDesktop
        desktop = MockDesktop()
        return {"initial_observation": desktop.observe(), "desktop_seed": "report-preview-demo"}
    def act(ctx):
        from ..cua import CUAAgent, MockDesktop
        desktop = MockDesktop()
        agent = CUAAgent(desktop, max_steps=4, max_actions=2)
        result = agent.run_open_report()
        return {"success": result["success"], "steps": result["steps"], "actions": result["actions"], "trace": result["trace"], "final_observation": result["final_observation"]}
    def verify(ctx):
        result = ctx.output("act")
        passed = result["success"] and result["actions"] == 1 and "Status: complete" in result["final_observation"]["visible_text"]
        return {"passed": passed, "criteria": {"goal_state_reached": result["success"], "bounded_action_count": result["actions"] <= 2, "postcondition_observed": "Status: complete" in result["final_observation"]["visible_text"]},
                "runtime_boundary": "Mock desktop only; does not operate a real browser or host desktop."}
    return workflow("computer-use-observe-act-verify", step("observe", observe), step("act", act, depends_on=("observe",)), step("verify", verify, depends_on=("act",)))
