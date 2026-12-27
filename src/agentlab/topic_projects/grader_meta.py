"""Grader calibration and meta-grader release decision from human-labelled cases."""
from __future__ import annotations
from .common import step, workflow


def build():
    def calibrate(ctx):
        from ..grading import load_rule_grader_calibration, RuleBasedGrader, MetaGrader
        config, cases = load_rule_grader_calibration()
        grader = RuleBasedGrader(tuple(config["required_terms"]), threshold=float(config["threshold"]))
        labels = [(case["answer"], case["expected_pass"]) for case in cases]
        thresholds = config["meta_grader_thresholds"]
        audit = MetaGrader(float(thresholds["minimum_accuracy"]), minimum_precision=float(thresholds["minimum_precision"]), minimum_recall=float(thresholds["minimum_recall"])).audit(grader, labels)
        return {"grader_name": config["name"], "case_count": len(cases), "audit": audit, "release_decision": "accept" if audit["reliable"] else "reject"}
    def slice_analysis(ctx):
        audit = ctx.output("calibrate")["audit"]
        return {"false_positives": audit["confusion_matrix"]["false_positive"], "false_negatives": audit["confusion_matrix"]["false_negative"],
                "precision": audit["precision"], "recall": audit["recall"], "warnings": audit.get("warnings", [])}
    def verify(ctx):
        result = ctx.output("calibrate")
        # This fixture is intentionally adversarial: the correct meta-decision is rejection.
        passed = result["case_count"] == 9 and result["release_decision"] == "reject" and result["audit"]["confusion_matrix"]["false_positive"] == 3
        return {"passed": passed, "criteria": {"calibration_fixture_loaded": result["case_count"] == 9, "weak_grader_rejected": result["release_decision"] == "reject", "false_positive_exposed": result["audit"]["confusion_matrix"]["false_positive"] == 3}}
    return workflow("grader-calibration-meta-verification", step("calibrate", calibrate), step("slice_analysis", slice_analysis, depends_on=("calibrate",)), step("verify", verify, depends_on=("slice_analysis",)))
