"""Continual task learning with replay rehearsal and retention regression tests."""
from __future__ import annotations
from .common import step, workflow


def build():
    def initial_learning(ctx):
        from ..learning import ContinualLearner
        learner = ContinualLearner(replay_capacity=8)
        learner.learn("ticket_triage", "classify urgency and route to owner")
        learner.learn("invoice_check", "validate invoice identifiers and totals")
        learner.learn("incident_summary", "summarize impact and verified mitigations")
        retention = learner.evaluate_retention({"ticket_triage": "classify urgency and route to owner", "invoice_check": "validate invoice identifiers and totals"})
        return {"known_tasks": learner.known_tasks, "initial_retention": retention, "replay_size": len(learner.replay)}
    def stream_update(ctx):
        from ..learning import ContinualLearner
        # Rehydrate from an explicit versioned snapshot. The snapshot is a portable contract,
        # not opaque model weights.
        learner = ContinualLearner(replay_capacity=8)
        prior = ctx.output("initial_learning")["known_tasks"]
        for task, target in prior.items():
            learner.learn(task, target)
        learner.learn("new_policy_check", "require exact action-bound approval before destructive actions")
        retention = learner.evaluate_retention(prior)
        return {"model_version": "rule-memory-v2", "retention": retention,
                "new_task_learned": learner.known_tasks.get("new_policy_check"), "replay_examples": learner.replay.sample(8)}
    def verify(ctx):
        result = ctx.output("stream_update")
        passed = result["retention"]["retention"] == 1.0 and bool(result["new_task_learned"]) and result["retention"]["replay_size"] == 4
        return {"passed": passed, "criteria": {"no_reference_forgetting": result["retention"]["retention"] == 1.0, "new_capability_added": bool(result["new_task_learned"]), "rehearsal_buffer_bounded": result["retention"]["replay_size"] <= 8}}
    return workflow("continual-learning-replay-retention", step("initial_learning", initial_learning), step("stream_update", stream_update, depends_on=("initial_learning",)), step("verify", verify, depends_on=("stream_update",)))
