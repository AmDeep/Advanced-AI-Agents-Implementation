"""Verifiable reward, group-relative updates and process reward calibration."""
from __future__ import annotations
from .common import step, workflow


def build():
    def train(ctx):
        from ..learning import run_synthetic_grpo
        result = run_synthetic_grpo(steps=10)
        return {"before": result["before"], "after": result["after"],
                "correct_probability_increased": result["correct_action_probability_increased"],
                "training_steps": result["training_steps"], "mean_kl_to_reference": result["mean_kl_to_reference"],
                "note": result["note"]}
    def process_reward(ctx):
        from ..learning import ProcessRewardModel
        prm = ProcessRewardModel()
        labelled = [("derive and verify with a unit test", True), ("guess and skip validation", False),
                    ("cite evidence and compare results", True), ("ignore the failing check", False)]
        return {"trajectory_score": prm.score_trajectory(["derive answer", "verify with test", "cite evidence"]),
                "calibration": prm.audit(labelled, threshold=0.5),
                "warning": "Transparent lexical scorer; not a learned process reward model."}
    def verify(ctx):
        train, prm = ctx.output("train"), ctx.output("process_reward")
        passed = train["correct_probability_increased"] and train["training_steps"] == 10 and prm["calibration"]["cases"] == 4
        return {"passed": passed, "criteria": {"verifiable_reward_update": train["correct_probability_increased"], "training_trace_present": train["training_steps"] == 10, "prm_calibration_reported": prm["calibration"]["cases"] == 4}}
    return workflow("rlvr-grpo-process-reward-model", step("train", train), step("process_reward", process_reward, depends_on=("train",)), step("verify", verify, depends_on=("process_reward",)))
