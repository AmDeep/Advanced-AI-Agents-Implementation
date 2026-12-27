"""Brief loading, validation and requirement traceability."""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from .models import FactoryPolicy, ReleaseBrief, Requirement

PROJECT_ID = re.compile(r"^[a-z][a-z0-9_]{2,39}$")
REQUIREMENT_ID = re.compile(r"^REQ-[0-9]{3}$")
TEST_METHOD = re.compile(r"^test_[a-z][a-z0-9_]{2,79}$")


class BriefValidationError(ValueError):
    """Raised for malformed, ambiguous or unsafe project briefs."""


class BriefLoader:
    def __init__(self, policy: FactoryPolicy | None = None) -> None:
        self.policy = policy or FactoryPolicy()

    def load(self, source: str | Path) -> ReleaseBrief:
        path = Path(source)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise BriefValidationError(f"cannot read valid JSON brief: {exc}") from exc
        return self.validate(data)

    def validate(self, data: Any) -> ReleaseBrief:
        required = {"project_id", "display_name", "purpose", "requirements"}
        if not isinstance(data, dict) or set(data) != required:
            raise BriefValidationError(f"brief must contain exactly: {', '.join(sorted(required))}")
        project_id = data["project_id"]
        if not isinstance(project_id, str) or not PROJECT_ID.fullmatch(project_id):
            raise BriefValidationError("project_id must be a safe lowercase Python package slug")
        display_name = self._text(data["display_name"], "display_name", 100)
        purpose = self._text(data["purpose"], "purpose", 600)
        raw = data["requirements"]
        if not isinstance(raw, list) or not 1 <= len(raw) <= self.policy.max_requirements:
            raise BriefValidationError(f"requirements must contain 1..{self.policy.max_requirements} items")
        requirements: list[Requirement] = []
        for index, item in enumerate(raw):
            if not isinstance(item, dict) or set(item) != {"id", "statement", "acceptance_test"}:
                raise BriefValidationError(f"requirement {index} must contain id, statement and acceptance_test")
            req_id = item["id"]
            test_name = item["acceptance_test"]
            if not isinstance(req_id, str) or not REQUIREMENT_ID.fullmatch(req_id):
                raise BriefValidationError(f"requirement {index} id must match REQ-NNN")
            if not isinstance(test_name, str) or not TEST_METHOD.fullmatch(test_name):
                raise BriefValidationError(f"requirement {req_id} acceptance_test must be a test_* method name")
            statement = self._text(item["statement"], f"{req_id}.statement", 500)
            requirements.append(Requirement(req_id, statement, test_name))
        ids = [item.requirement_id for item in requirements]
        tests = [item.acceptance_test for item in requirements]
        if len(ids) != len(set(ids)):
            raise BriefValidationError("requirement IDs must be unique")
        if len(tests) != len(set(tests)):
            raise BriefValidationError("each requirement must map to a unique acceptance test")
        return ReleaseBrief(project_id, display_name, purpose, tuple(requirements))

    @staticmethod
    def _text(value: Any, name: str, limit: int) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise BriefValidationError(f"{name} must be non-empty and at most {limit} characters")
        return value.strip()
