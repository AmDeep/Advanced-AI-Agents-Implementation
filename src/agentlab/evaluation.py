"""Repeatable evaluation suites with failure isolation and stratified outcomes."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Any


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    input_text: str
    expected_substring: str
    category: str = "general"
    severity: str = "normal"


class EvaluationSuite:
    def __init__(self, cases: list[EvalCase]) -> None:
        if not cases:
            raise ValueError("evaluation suite must have cases")
        ids = [case.case_id for case in cases]
        if any(not item.strip() for item in ids) or len(ids) != len(set(ids)):
            raise ValueError("evaluation case IDs must be non-empty and unique")
        if any(not case.expected_substring for case in cases):
            raise ValueError("expected_substring must be non-empty")
        self.cases = tuple(cases)

    def run(self, system: Callable[[str], str]) -> dict[str, Any]:
        rows = []
        categories: dict[str, list[int]] = {}
        for case in self.cases:
            try:
                output = system(case.input_text)
                if not isinstance(output, str):
                    raise TypeError("system output must be a string")
                error = None
            except Exception as exc:
                output = ""
                error = f"{type(exc).__name__}: {exc}"
            passed = error is None and case.expected_substring.casefold() in output.casefold()
            category = categories.setdefault(case.category, [0, 0])
            category[0] += int(passed)
            category[1] += 1
            rows.append({
                "case_id": case.case_id, "category": case.category,
                "severity": case.severity, "passed": passed,
                "output": output, "error": error,
            })
        passed_count = sum(bool(row["passed"]) for row in rows)
        return {
            "total": len(rows),
            "passed": passed_count,
            "failed": len(rows) - passed_count,
            "accuracy": passed_count / len(rows),
            "category_accuracy": {name: values[0] / values[1] for name, values in sorted(categories.items())},
            "cases": rows,
        }


@dataclass(frozen=True)
class EnvironmentEvalCase:
    """A task whose success is judged from structured final environment state."""

    case_id: str
    input_text: str
    expected_state: dict[str, Any]
    category: str = "general"
    severity: str = "normal"


class EnvironmentEvaluationSuite:
    """Evaluate terminal state, not just an agent's natural-language claim.

    `expected_state` maps dotted JSON paths to exact expected values, for example
    `{"order.status": "submitted", "side_effects.email_count": 1}`.
    This mirrors the state-oriented philosophy of tool-agent evaluations while
    remaining a small, dependency-free local evaluator.
    """

    def __init__(self, cases: list[EnvironmentEvalCase]) -> None:
        if not isinstance(cases, list) or not cases or any(not isinstance(case, EnvironmentEvalCase) for case in cases):
            raise ValueError("environment evaluation requires EnvironmentEvalCase values")
        ids = [case.case_id for case in cases]
        if any(not isinstance(item, str) or not item.strip() for item in ids) or len(ids) != len(set(ids)):
            raise ValueError("environment evaluation case IDs must be non-empty and unique")
        for case in cases:
            if not isinstance(case.input_text, str) or not isinstance(case.expected_state, dict) or not case.expected_state:
                raise ValueError(f"case {case.case_id}: input_text and expected_state are required")
            if not case.category.strip() or not case.severity.strip():
                raise ValueError(f"case {case.case_id}: category and severity must be non-empty")
            if any(not isinstance(path, str) or not path.strip() for path in case.expected_state):
                raise ValueError(f"case {case.case_id}: expected state paths must be non-empty strings")
        self.cases = tuple(cases)

    @staticmethod
    def _read_path(state: dict[str, Any], path: str) -> Any:
        value: Any = state
        for part in path.split("."):
            if isinstance(value, dict) and part in value:
                value = value[part]
            elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
                value = value[int(part)]
            else:
                raise KeyError(path)
        return value

    @staticmethod
    def _same_value(actual: Any, expected: Any) -> bool:
        # Avoid Python's bool/int equality surprise when state schemas distinguish them.
        if isinstance(expected, bool) or isinstance(expected, int) and not isinstance(expected, bool):
            return type(actual) is type(expected) and actual == expected
        return actual == expected

    def run(self, system: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
        if not callable(system):
            raise TypeError("system must be callable")
        rows: list[dict[str, Any]] = []
        category_stats: dict[str, list[int]] = {}
        severity_stats: dict[str, list[int]] = {}
        for case in self.cases:
            try:
                state = system(case.input_text)
                if not isinstance(state, dict):
                    raise TypeError("environment system must return a dictionary state")
                error = None
            except Exception as exc:
                state = {}
                error = f"{type(exc).__name__}: {exc}"
            assertions = []
            for path, expected in case.expected_state.items():
                try:
                    actual = self._read_path(state, path)
                    found = True
                except KeyError:
                    actual = None
                    found = False
                passed = error is None and found and self._same_value(actual, expected)
                assertions.append({"path": path, "expected": expected, "actual": actual, "found": found, "passed": passed})
            passed_case = error is None and bool(assertions) and all(row["passed"] for row in assertions)
            cat = category_stats.setdefault(case.category, [0, 0])
            sev = severity_stats.setdefault(case.severity, [0, 0])
            cat[0] += int(passed_case); cat[1] += 1
            sev[0] += int(passed_case); sev[1] += 1
            rows.append({
                "case_id": case.case_id, "category": case.category, "severity": case.severity,
                "passed": passed_case, "assertions": assertions, "error": error,
            })
        passed_count = sum(bool(row["passed"]) for row in rows)
        total = len(rows)
        return {
            "total": total, "passed": passed_count, "failed": total - passed_count,
            "accuracy": passed_count / total,
            "category_accuracy": {key: values[0] / values[1] for key, values in sorted(category_stats.items())},
            "severity_accuracy": {key: values[0] / values[1] for key, values in sorted(severity_stats.items())},
            "cases": rows,
            "evidence_boundary": "exact structured terminal-state assertions; not a semantic reasoning judge",
        }
