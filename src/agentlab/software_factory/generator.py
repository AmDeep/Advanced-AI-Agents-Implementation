"""Deterministic multi-module package generator with traceable acceptance tests."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Mapping

from .models import BuildPlan, FactoryPolicy, ReleaseBrief


@dataclass(frozen=True)
class GeneratedFile:
    path: str
    content: str
    sha256: str
    size_bytes: int


class TemplateGenerationError(RuntimeError):
    pass


class RiskServiceTemplate:
    """A non-LLM template that makes the factory itself reproducible."""

    def render(self, brief: ReleaseBrief) -> dict[str, str]:
        package = brief.project_id
        files = {
            f"src/{package}/__init__.py": self._init(),
            f"src/{package}/models.py": self._models(),
            f"src/{package}/policy.py": self._policy(),
            f"src/{package}/scoring.py": self._scoring(),
            f"src/{package}/service.py": self._service(),
            f"src/{package}/cli.py": self._cli(),
            f"src/{package}/__main__.py": self._main(),
            "tests/test_scoring.py": self._scoring_tests(package),
            "tests/test_service.py": self._service_tests(package),
            "README.md": self._readme(brief),
            "pyproject.toml": self._pyproject(package, brief.display_name),
        }
        return files

    @staticmethod
    def _init() -> str:
        return '''"""Generated risk assessment package."""
from .models import RiskAssessment, RiskEvent
from .policy import DEFAULT_POLICY, RiskPolicy
from .scoring import RiskScorer
from .service import RiskAssessmentService

__all__ = ["RiskAssessment", "RiskEvent", "RiskPolicy", "DEFAULT_POLICY", "RiskScorer", "RiskAssessmentService"]
'''

    @staticmethod
    def _models() -> str:
        return '''"""Validated domain models for risk scoring."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RiskEvent:
    event_id: str
    severity: str
    source: str = "unspecified"

    @classmethod
    def from_mapping(cls, value: Any, index: int) -> "RiskEvent":
        if not isinstance(value, dict):
            raise TypeError(f"event {index} must be an object")
        allowed = {"event_id", "severity", "source"}
        if set(value) - allowed:
            raise ValueError(f"event {index} contains unknown fields")
        event_id, severity = value.get("event_id"), value.get("severity")
        source = value.get("source", "unspecified")
        for name, field_value in (("event_id", event_id), ("severity", severity), ("source", source)):
            if not isinstance(field_value, str) or not field_value.strip() or len(field_value) > 100:
                raise ValueError(f"event {index} {name} must be a non-empty string up to 100 characters")
        return cls(event_id.strip(), severity.strip().casefold(), source.strip())


@dataclass(frozen=True)
class RiskAssessment:
    case_id: str
    score: int
    band: str
    event_count: int
    uncapped_score: int
    severity_counts: tuple[tuple[str, int], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "score": self.score,
            "band": self.band,
            "event_count": self.event_count,
            "uncapped_score": self.uncapped_score,
            "severity_counts": dict(self.severity_counts),
        }
'''

    @staticmethod
    def _policy() -> str:
        return '''"""Immutable scoring policy and classification boundaries."""
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class RiskPolicy:
    weights: tuple[tuple[str, int], ...] = (("low", 5), ("medium", 15), ("high", 30), ("critical", 50))
    thresholds: tuple[int, int, int] = (25, 60, 85)
    maximum_score: int = 100
    max_events_per_case: int = 1000

    def __post_init__(self) -> None:
        if not isinstance(self.weights, tuple) or not self.weights:
            raise ValueError("weights must be a non-empty tuple")
        if any(not isinstance(item, tuple) or len(item) != 2 for item in self.weights):
            raise ValueError("each severity weight must be a name/value pair")
        names = [item[0] for item in self.weights]
        values = [item[1] for item in self.weights]
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError("severity names must be non-empty strings")
        if len(names) != len(set(names)):
            raise ValueError("severity weights must have unique names")
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in values):
            raise ValueError("severity weights must be non-negative integers")
        if isinstance(self.maximum_score, bool) or not isinstance(self.maximum_score, int) or self.maximum_score != 100:
            raise ValueError("this release template currently requires maximum_score=100")
        if not isinstance(self.thresholds, tuple) or len(self.thresholds) != 3:
            raise ValueError("three ascending risk thresholds are required")
        if any(not isinstance(value, int) or isinstance(value, bool) for value in self.thresholds):
            raise ValueError("risk thresholds must be integers")
        if not (0 < self.thresholds[0] < self.thresholds[1] < self.thresholds[2] < self.maximum_score):
            raise ValueError("risk thresholds must be strictly ascending inside the score range")
        if isinstance(self.max_events_per_case, bool) or not isinstance(self.max_events_per_case, int) or self.max_events_per_case < 1:
            raise ValueError("max_events_per_case must be a positive integer")

    @property
    def weight_map(self) -> Mapping[str, int]:
        return dict(self.weights)

    def classify(self, score: int) -> str:
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= self.maximum_score:
            raise ValueError("score must be an integer between 0 and 100")
        low, medium, high = self.thresholds
        if score < low:
            return "low"
        if score < medium:
            return "medium"
        if score < high:
            return "high"
        return "critical"


DEFAULT_POLICY = RiskPolicy()
'''

    @staticmethod
    def _scoring() -> str:
        return '''"""Deterministic scorer with input validation and explainable breakdowns."""
from collections.abc import Iterable
from .models import RiskAssessment, RiskEvent
from .policy import DEFAULT_POLICY, RiskPolicy


class RiskScorer:
    def __init__(self, policy: RiskPolicy = DEFAULT_POLICY) -> None:
        self.policy = policy

    def score(self, case_id: str, events: Iterable[dict[str, object]]) -> RiskAssessment:
        if not isinstance(case_id, str) or not case_id.strip() or len(case_id) > 100:
            raise ValueError("case_id must be a non-empty string up to 100 characters")
        if isinstance(events, (str, bytes, dict)):
            raise TypeError("events must be an iterable of event objects")
        parsed = []
        for index, value in enumerate(events):
            if index >= self.policy.max_events_per_case:
                raise ValueError("event count exceeds max_events_per_case")
            parsed.append(RiskEvent.from_mapping(value, index))
        identifiers = [event.event_id for event in parsed]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("event_id values must be unique within a case")
        counts = {severity: 0 for severity in self.policy.weight_map}
        total = 0
        for event in parsed:
            if event.severity not in counts:
                raise ValueError(f"unsupported severity: {event.severity}")
            counts[event.severity] += 1
            total += self.policy.weight_map[event.severity]
        score = min(self.policy.maximum_score, total)
        return RiskAssessment(case_id.strip(), score, self.policy.classify(score), len(parsed), total,
                              tuple(sorted(counts.items())))
'''

    @staticmethod
    def _service() -> str:
        return '''"""Application service for one or more risk cases."""
from collections.abc import Iterable
from .models import RiskAssessment
from .scoring import RiskScorer


class RiskAssessmentService:
    def __init__(self, scorer: RiskScorer | None = None) -> None:
        self.scorer = scorer or RiskScorer()

    def assess(self, payload: dict[str, object]) -> RiskAssessment:
        if not isinstance(payload, dict) or set(payload) != {"case_id", "events"}:
            raise ValueError("case payload must contain exactly case_id and events")
        events = payload["events"]
        if not isinstance(events, list):
            raise TypeError("events must be a JSON array")
        return self.scorer.score(payload["case_id"], events)

    def assess_many(self, payloads: Iterable[dict[str, object]]) -> list[RiskAssessment]:
        results = []
        seen: set[str] = set()
        for payload in payloads:
            result = self.assess(payload)
            if result.case_id in seen:
                raise ValueError(f"duplicate case_id: {result.case_id}")
            seen.add(result.case_id)
            results.append(result)
        return results
'''

    @staticmethod
    def _cli() -> str:
        return '''"""Command-line interface: read a JSON case and print a JSON assessment."""
import argparse
import json
from pathlib import Path
from .service import RiskAssessmentService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assess deterministic operational risk")
    parser.add_argument("input", type=Path, help="JSON file containing case_id and events")
    args = parser.parse_args(argv)
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        assessment = RiskAssessmentService().assess(payload)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(assessment.to_dict(), indent=2, sort_keys=True))
    return 0
'''

    @staticmethod
    def _main() -> str:
        return '''"""Allow ``python -m package`` execution."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
'''

    @staticmethod
    def _scoring_tests(package: str) -> str:
        return f'''"""Unit tests for scoring boundaries and malformed data."""
import unittest
from {package}.scoring import RiskScorer
from {package}.policy import RiskPolicy


class RiskScorerTests(unittest.TestCase):
    def setUp(self):
        self.scorer = RiskScorer()

    def test_empty_event_stream_is_zero(self):
        assessment = self.scorer.score("case-empty", [])
        self.assertEqual((assessment.score, assessment.band, assessment.event_count), (0, "low", 0))

    def test_severity_weights_are_added(self):
        assessment = self.scorer.score("case-weights", [
            {{"event_id": "1", "severity": "low"}},
            {{"event_id": "2", "severity": "high"}},
        ])
        self.assertEqual(assessment.uncapped_score, 35)
        self.assertEqual(assessment.score, 35)

    def test_score_is_capped_at_one_hundred(self):
        events = [{{"event_id": str(i), "severity": "critical"}} for i in range(5)]
        assessment = self.scorer.score("case-cap", events)
        self.assertEqual(assessment.score, 100)
        self.assertEqual(assessment.uncapped_score, 250)

    def test_unknown_severity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported severity"):
            self.scorer.score("case-bad", [{{"event_id": "1", "severity": "unclassified"}}])

    def test_duplicate_event_ids_are_rejected(self):
        events = [{{"event_id": "same", "severity": "low"}}] * 2
        with self.assertRaisesRegex(ValueError, "unique"):
            self.scorer.score("case-dup", events)

    def test_non_mapping_event_is_rejected(self):
        with self.assertRaises(TypeError):
            self.scorer.score("case-type", ["not-an-event"])

    def test_risk_threshold_boundaries(self):
        policy = RiskPolicy()
        self.assertEqual([policy.classify(x) for x in (24, 25, 60, 85)],
                         ["low", "medium", "high", "critical"])

    def test_invalid_boolean_score_is_rejected(self):
        with self.assertRaises(ValueError):
            RiskPolicy().classify(True)

    def test_invalid_duplicate_policy_weights_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            RiskPolicy(weights=(("low", 1), ("low", 2)))

    def test_event_limit_is_enforced(self):
        scorer = RiskScorer(RiskPolicy(max_events_per_case=1))
        events = [
            {{"event_id": "one", "severity": "low"}},
            {{"event_id": "two", "severity": "low"}},
        ]
        with self.assertRaisesRegex(ValueError, "max_events_per_case"):
            scorer.score("case-limit", events)
'''

    @staticmethod
    def _service_tests(package: str) -> str:
        return f'''"""Application service and JSON-facing contract tests."""
import unittest
from {package}.service import RiskAssessmentService


class RiskAssessmentServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = RiskAssessmentService()

    def test_service_assesses_json_case(self):
        result = self.service.assess({{"case_id": "svc-1", "events": [
            {{"event_id": "e1", "severity": "medium", "source": "monitor"}}
        ]}})
        self.assertEqual(result.to_dict()["case_id"], "svc-1")
        self.assertEqual(result.score, 15)

    def test_payload_rejects_unknown_fields(self):
        with self.assertRaises(ValueError):
            self.service.assess({{"case_id": "x", "events": [], "approved": True}})

    def test_batch_rejects_duplicate_case_ids(self):
        payloads = [{{"case_id": "x", "events": []}}] * 2
        with self.assertRaisesRegex(ValueError, "duplicate case_id"):
            self.service.assess_many(payloads)

    def test_events_must_be_json_array(self):
        with self.assertRaises(TypeError):
            self.service.assess({{"case_id": "x", "events": {{}}}})
'''

    @staticmethod
    def _readme(brief: ReleaseBrief) -> str:
        requirements = "\n".join(
            f"- **{req.requirement_id}** — {req.statement} (`{req.acceptance_test}`)"
            for req in brief.requirements
        )
        return (
            f"# {brief.display_name}\n\n{brief.purpose}\n\n"
            "## Functional architecture\n\n"
            "`models.py` defines immutable domain records; `policy.py` owns scoring rules; "
            "`scoring.py` implements deterministic scoring; `service.py` exposes application operations; "
            "`cli.py` provides the JSON command-line boundary.\n\n"
            "## Requirements and acceptance tests\n\n" + requirements + "\n\n"
            "## Run\n\n```bash\npython -m pip install -e .\npython -m unittest discover -s tests -v\n"
            "python -m " + brief.project_id + " path/to/case.json\n```\n\n"
            "The generated package is deterministic, dependency-light, and includes no network or external side effects.\n"
        )

    @staticmethod
    def _pyproject(package: str, display_name: str) -> str:
        return f'''[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "{package.replace('_', '-') }"
version = "0.1.0"
description = "{display_name} generated by Agent Systems Lab"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
{package.replace('_', '-')} = "{package}.cli:main"

[tool.setuptools]
package-dir = {{"" = "src"}}

[tool.setuptools.packages.find]
where = ["src"]
'''


class PackageGenerator:
    def __init__(self, policy: FactoryPolicy | None = None, template: RiskServiceTemplate | None = None) -> None:
        self.policy = policy or FactoryPolicy()
        self.template = template or RiskServiceTemplate()

    def build_plan(self, brief: ReleaseBrief) -> BuildPlan:
        package = brief.project_id
        planned = (
            f"src/{package}/__init__.py", f"src/{package}/models.py", f"src/{package}/policy.py",
            f"src/{package}/scoring.py", f"src/{package}/service.py", f"src/{package}/cli.py",
            f"src/{package}/__main__.py", "tests/test_scoring.py", "tests/test_service.py",
            "README.md", "pyproject.toml",
        )
        if len(planned) > self.policy.max_generated_files:
            raise TemplateGenerationError("planned generated files exceed policy limit")
        return BuildPlan(
            brief.project_id, package, tuple(req.requirement_id for req in brief.requirements), planned,
            ("brief-schema", "requirement-traceability", "source-policy", "compile", "unit-tests",
             "cli-contract", "artifact-manifest"),
        )

    def render(self, brief: ReleaseBrief, plan: BuildPlan) -> dict[str, str]:
        if brief.project_id != plan.project_id:
            raise TemplateGenerationError("brief and plan project IDs differ")
        files = self.template.render(brief)
        if tuple(sorted(files)) != tuple(sorted(plan.planned_files)):
            raise TemplateGenerationError("template output differs from the reviewed build plan")
        total_bytes = sum(len(content.encode("utf-8")) for content in files.values())
        if total_bytes > self.policy.max_source_bytes:
            raise TemplateGenerationError("generated source exceeds byte budget")
        return files

    @staticmethod
    def describe_files(files: Mapping[str, str]) -> tuple[GeneratedFile, ...]:
        result = []
        for path, content in sorted(files.items()):
            raw = content.encode("utf-8")
            result.append(GeneratedFile(path, content, hashlib.sha256(raw).hexdigest(), len(raw)))
        return tuple(result)
