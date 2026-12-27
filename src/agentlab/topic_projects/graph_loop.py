"""Conditional graph execution with bounded QA repair loop and convergence trace."""
from __future__ import annotations
from .common import step, workflow


def build():
    def execute_graph(ctx):
        from ..graph import Node, Edge, GraphWorkflow
        def inspect(state):
            return {**state, "quality_score": max(0.0, 0.55 + 0.15 * state.get("repair_count", 0)), "inspections": state.get("inspections", 0) + 1}
        def repair(state):
            return {**state, "repair_count": state.get("repair_count", 0) + 1, "last_repair": "added_missing_validation"}
        # A separate terminal node makes successful completion explicit.
        graph = GraphWorkflow([Node("inspect", inspect), Node("repair", repair), Node("done", lambda s: {**s, "accepted": True})],
            [Edge("inspect", "repair", lambda s: s["quality_score"] < 0.9), Edge("inspect", "done", lambda s: s["quality_score"] >= 0.9), Edge("repair", "inspect")], max_steps=8)
        result = graph.run("inspect", {"repair_count": 0, "inspections": 0}, stop=lambda s: s.get("accepted") is True)
        return {"terminated": result["terminated"], "reason": result["reason"], "trace": result["trace"], "state": result["state"], "steps": result["steps"]}
    def verify(ctx):
        result = ctx.output("execute_graph")
        passed = result["terminated"] and result["state"].get("accepted") is True and result["steps"] <= 8
        return {"passed": passed, "criteria": {"convergence": passed, "bounded_steps": result["steps"] <= 8, "repair_occurred": result["state"].get("repair_count", 0) >= 1}}
    return workflow("graph-loop-quality-convergence", step("execute_graph", execute_graph), step("verify", verify, depends_on=("execute_graph",)))
