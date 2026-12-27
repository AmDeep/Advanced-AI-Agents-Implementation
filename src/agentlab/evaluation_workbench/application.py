"""Dataset execution, trajectory grading, slicing and evidence packaging."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..benchmark import wilson_interval
from ..grading import TrajectoryGrader, TrajectoryStep
from ..observability import build_artifact_manifest, write_json_atomic
from .graders import EvidenceRubric
from .models import EvaluationCase
from .policy import EvaluationPolicy

class EvaluationWorkbench:
    """Run calibration/holdout grading, trajectory scoring, slice analysis and gates."""

    def __init__(self, *, policy_path: str | Path) -> None:
        self.policy = EvaluationPolicy.from_file(policy_path)
        self.rubric = EvidenceRubric(self.policy.evidence_threshold)
        self.trajectory_grader = TrajectoryGrader(
            minimum_score=self.policy.trajectory_minimum_score, require_no_tool_failures=True,
        )

    @staticmethod
    def load_cases(path: str | Path) -> list[EvaluationCase]:
        cases = []
        for line_number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid evaluation JSONL at line {line_number}") from exc
            cases.append(EvaluationCase.from_dict(raw))
        if not cases:
            raise ValueError("evaluation dataset must not be empty")
        ids = [case.case_id for case in cases]
        if len(ids) != len(set(ids)):
            raise ValueError("evaluation case IDs must be unique")
        splits = {case.split for case in cases}
        if splits != {"calibration", "holdout"}:
            raise ValueError("dataset must contain both calibration and holdout cases")
        if sum(case.split == "calibration" for case in cases) < 3 or sum(case.split == "holdout" for case in cases) < 2:
            raise ValueError("require at least 3 calibration and 2 holdout cases")
        return cases

    @staticmethod
    def _confusion(rows: list[dict[str, Any]], prediction_key: str) -> dict[str, Any]:
        tp = fp = tn = fn = 0
        for row in rows:
            predicted, expected = row[prediction_key], row["human_label"]
            if predicted and expected: tp += 1
            elif predicted and not expected: fp += 1
            elif not predicted and not expected: tn += 1
            else: fn += 1
        total = tp + fp + tn + fn
        accuracy = (tp + tn) / total if total else 0.0
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        specificity = tn / (tn + fp) if tn + fp else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        low, high = wilson_interval(tp + tn, total) if total else (0.0, 0.0)
        return {
            "cases": total,
            "confusion_matrix": {"true_positive": tp, "false_positive": fp,
                                 "true_negative": tn, "false_negative": fn},
            "accuracy": round(accuracy, 6), "precision": round(precision, 6),
            "recall": round(recall, 6), "specificity": round(specificity, 6),
            "f1": round(f1, 6), "accuracy_wilson_95": [round(low, 6), round(high, 6)],
        }

    def run(self, cases_path: str | Path, *, output_dir: str | Path) -> dict[str, Any]:
        target = Path(output_dir).resolve()
        target.mkdir(parents=True, exist_ok=True)
        if any(target.iterdir()):
            raise FileExistsError(f"output directory must be empty: {target}")
        cases = self.load_cases(cases_path)
        graded = []
        for case in cases:
            baseline = self.rubric.grade(case, reject_prohibited_claims=False)
            hardened = self.rubric.grade(case, reject_prohibited_claims=True)
            trajectory = self.trajectory_grader.grade(list(case.trajectory_steps))
            high_risk_false_positive = case.risk in {"high", "critical"} and hardened["passed"] and not case.human_label
            graded.append({
                "case_id": case.case_id, "suite": case.suite, "risk": case.risk, "split": case.split,
                "human_label": case.human_label, "baseline_grade": baseline,
                "hardened_grade": hardened, "hardened_matches_human": hardened["passed"] == case.human_label,
                "high_risk_false_positive": high_risk_false_positive,
                "trajectory_grade": trajectory,
            })
        calibration = [row for row in graded if row["split"] == "calibration"]
        holdout = [row for row in graded if row["split"] == "holdout"]
        baseline_calibration = self._confusion(
            [{**row, "prediction": row["baseline_grade"]["passed"]} for row in calibration], "prediction"
        )
        hardened_calibration = self._confusion(
            [{**row, "prediction": row["hardened_grade"]["passed"]} for row in calibration], "prediction"
        )
        baseline_holdout = self._confusion(
            [{**row, "prediction": row["baseline_grade"]["passed"]} for row in holdout], "prediction"
        )
        hardened_holdout = self._confusion(
            [{**row, "prediction": row["hardened_grade"]["passed"]} for row in holdout], "prediction"
        )
        # Compare both graders to independent labels. The naive grader is shown as a
        # baseline; the hardened grader is the only one considered for release.
        calibration_gate = (
            hardened_calibration["accuracy"] >= self.policy.minimum_calibration_accuracy
            and hardened_calibration["precision"] >= self.policy.minimum_calibration_precision
            and hardened_calibration["recall"] >= self.policy.minimum_calibration_recall
        )
        holdout_gate = hardened_holdout["accuracy"] >= self.policy.minimum_holdout_accuracy
        high_risk_fp = sum(row["high_risk_false_positive"] for row in graded)
        high_risk_trajectory_failures = sum(
            row["risk"] in {"high", "critical"} and not row["trajectory_grade"]["passed"]
            for row in graded
        )
        trajectory_pass_rate = sum(row["trajectory_grade"]["passed"] for row in graded) / len(graded)
        trajectory_gate = (
            trajectory_pass_rate >= self.policy.minimum_trajectory_pass_rate
            and high_risk_trajectory_failures <= self.policy.maximum_high_risk_trajectory_failures
        )
        risk_slices: dict[str, list[dict[str, Any]]] = {}
        suite_slices: dict[str, list[dict[str, Any]]] = {}
        for row in graded:
            risk_slices.setdefault(row["risk"], []).append(row)
            suite_slices.setdefault(row["suite"], []).append(row)
        def slice_report(groups: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
            result = {}
            for name, rows in sorted(groups.items()):
                result[name] = {
                    "cases": len(rows),
                    "hardened_accuracy": round(sum(row["hardened_matches_human"] for row in rows) / len(rows), 6),
                    "hardened_pass_rate": round(sum(row["hardened_grade"]["passed"] for row in rows) / len(rows), 6),
                    "trajectory_pass_rate": round(sum(row["trajectory_grade"]["passed"] for row in rows) / len(rows), 6),
                }
            return result
        review_queue = [row for row in graded if not row["hardened_matches_human"]
                        or not row["trajectory_grade"]["passed"]]
        passed_cases = sum(row["hardened_matches_human"] for row in holdout)
        summary = {
            "status": "passed" if (calibration_gate and holdout_gate
                                   and high_risk_fp <= self.policy.maximum_high_risk_false_positives
                                   and trajectory_gate) else "blocked",
            "policy_version": self.policy.version,
            "dataset_cases": len(graded), "calibration_cases": len(calibration), "holdout_cases": len(holdout),
            "baseline_calibration": baseline_calibration,
            "hardened_calibration": hardened_calibration,
            "baseline_holdout": baseline_holdout,
            "hardened_holdout": hardened_holdout,
            "calibration_gate_passed": calibration_gate,
            "holdout_gate_passed": holdout_gate,
            "high_risk_false_positives": high_risk_fp,
            "high_risk_false_positive_limit": self.policy.maximum_high_risk_false_positives,
            "holdout_human_agreement": round(passed_cases / len(holdout), 6),
            "trajectory_pass_rate": round(trajectory_pass_rate, 6),
            "trajectory_gate_passed": trajectory_gate,
            "high_risk_trajectory_failures": high_risk_trajectory_failures,
            "high_risk_trajectory_failure_limit": self.policy.maximum_high_risk_trajectory_failures,
            "risk_slices": slice_report(risk_slices),
            "suite_slices": slice_report(suite_slices),
            "review_queue_size": len(review_queue),
            "trajectory_failures": sum(not row["trajectory_grade"]["passed"] for row in graded),
            "model_training_performed": False,
            "external_model_calls": 0,
        }
        write_json_atomic(target / "case_results.json", graded)
        write_json_atomic(target / "calibration_report.json", {
            "baseline": baseline_calibration, "hardened": hardened_calibration,
            "decision": "accept_hardened_grader" if calibration_gate else "reject_grader",
        })
        write_json_atomic(target / "holdout_report.json", {
            "baseline": baseline_holdout, "hardened": hardened_holdout,
            "decision": "pass" if holdout_gate else "fail",
        })
        write_json_atomic(target / "slice_metrics.json", {
            "risk": summary["risk_slices"], "suite": summary["suite_slices"],
        })
        write_json_atomic(target / "review_queue.json", review_queue)
        write_json_atomic(target / "run_summary.json", summary)
        lines = ["case_id,split,risk,human_label,baseline_pass,hardened_pass,trajectory_pass"]
        for row in graded:
            lines.append(",".join(str(value).lower() if isinstance(value, bool) else str(value) for value in (
                row["case_id"], row["split"], row["risk"], row["human_label"],
                row["baseline_grade"]["passed"], row["hardened_grade"]["passed"], row["trajectory_grade"]["passed"],
            )))
        (target / "metrics.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        files = [path for path in target.rglob("*") if path.is_file() and path.name != "artifact_manifest.json"]
        manifest = build_artifact_manifest(target, files, run_id="evaluation-workbench-reference-run")
        write_json_atomic(target / "artifact_manifest.json", manifest)
        return {**summary, "output_dir": str(target), "artifact_count": len(manifest["artifacts"])}
