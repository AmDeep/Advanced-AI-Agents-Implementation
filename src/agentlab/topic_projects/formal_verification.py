"""Exhaustive finite-state exploration with safe and intentionally broken policies."""
from __future__ import annotations
from .common import step, workflow


def build():
    def model(ctx):
        from ..verification import Invariant, verify_state_invariants
        # State = (status, approval_present); only guarded transitions are included.
        def transitions(state):
            status, approved = state
            if status == "draft":
                yield "approve", ("approved", True)
                yield "reject", ("rejected", False)
            elif status == "approved":
                yield "execute", ("executing", True)
            elif status == "executing":
                yield "complete", ("completed", True)
        invariant = Invariant("terminal_requires_approval", lambda s: s[0] != "completed" or s[1], "completed state must have approval evidence")
        safe = verify_state_invariants(("draft", False), transitions, [invariant])
        def unsafe_transitions(state):
            if state[0] == "draft":
                yield "bypass_approval", ("completed", False)
        unsafe = verify_state_invariants(("draft", False), unsafe_transitions, [invariant])
        return {"safe_model": vars(safe), "unsafe_model": vars(unsafe), "safe_visited_states": safe.visited_states,
                "counterexample": list(unsafe.counterexample or ())}
    def verify(ctx):
        result = ctx.output("model")
        passed = result["safe_model"]["passed"] is True and result["unsafe_model"]["passed"] is False and bool(result["counterexample"])
        return {"passed": passed, "criteria": {"safe_model_holds": result["safe_model"]["passed"], "unsafe_policy_counterexample_found": not result["unsafe_model"]["passed"]}}
    return workflow("formal-verification-model-checking", step("model", model), step("verify", verify, depends_on=("model",)))
