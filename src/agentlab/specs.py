"""Structured project briefs with explicit constraints and acceptance criteria."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AcceptanceCriterion:
    criterion_id: str
    description: str
    required: bool = True


@dataclass(frozen=True)
class ProjectBrief:
    name: str
    objective: str
    constraints: tuple[str, ...]
    acceptance: tuple[AcceptanceCriterion, ...]
    out_of_scope: tuple[str, ...] = ()
    risk_notes: tuple[str, ...] = ()

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.name, str) or not self.name.strip():
            errors.append("name must not be blank")
        if not isinstance(self.objective, str) or len(self.objective.strip()) < 20:
            errors.append("objective must be at least 20 characters")
        if not isinstance(self.acceptance, (tuple, list)) or not self.acceptance:
            errors.append("at least one acceptance criterion is required")
        for label, values in (
            ("constraints", self.constraints),
            ("out_of_scope", self.out_of_scope),
            ("risk_notes", self.risk_notes),
        ):
            if not isinstance(values, (tuple, list)) or any(not isinstance(value, str) or not value.strip() for value in values):
                errors.append(f"{label} entries must be non-empty strings")
        seen: set[str] = set()
        for item in self.acceptance if isinstance(self.acceptance, (tuple, list)) else ():
            if not isinstance(item, AcceptanceCriterion):
                errors.append("acceptance entries must be AcceptanceCriterion objects")
                continue
            if not isinstance(item.criterion_id, str) or not item.criterion_id.strip():
                errors.append("criterion ids must not be blank")
            if not isinstance(item.description, str) or not item.description.strip():
                errors.append(f"criterion {item.criterion_id!r} description must not be blank")
            if not isinstance(item.required, bool):
                errors.append(f"criterion {item.criterion_id!r} required must be a boolean")
            if item.criterion_id in seen:
                errors.append(f"duplicate criterion id: {item.criterion_id}")
            seen.add(item.criterion_id)
        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "objective": self.objective,
            "constraints": list(self.constraints),
            "acceptance": [vars(item) for item in self.acceptance],
            "out_of_scope": list(self.out_of_scope),
            "risk_notes": list(self.risk_notes),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ProjectBrief":
        if not isinstance(payload, dict):
            raise TypeError("brief must be a JSON object")
        allowed = {"name", "objective", "constraints", "acceptance", "out_of_scope", "risk_notes"}
        unknown = set(payload) - allowed
        if unknown:
            raise ValueError(f"unexpected brief field(s): {', '.join(sorted(unknown))}")

        def text_field(name: str, *, required: bool = True) -> str:
            value = payload.get(name, "" if required else None)
            if value is None and not required:
                return ""
            if not isinstance(value, str):
                raise TypeError(f"brief field {name!r} must be a string")
            return value

        def string_list(name: str) -> tuple[str, ...]:
            values = payload.get(name, [])
            if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
                raise TypeError(f"brief field {name!r} must be an array of strings")
            return tuple(values)

        raw_acceptance = payload.get("acceptance", [])
        if not isinstance(raw_acceptance, list):
            raise TypeError("brief field 'acceptance' must be an array")
        acceptance_items = []
        for index, item in enumerate(raw_acceptance):
            if not isinstance(item, dict):
                raise TypeError(f"acceptance item {index} must be an object")
            if set(item) - {"criterion_id", "description", "required"}:
                raise ValueError(f"acceptance item {index} has unexpected fields")
            criterion_id = item.get("criterion_id", "")
            description = item.get("description", "")
            required = item.get("required", True)
            if not isinstance(criterion_id, str) or not isinstance(description, str) or not isinstance(required, bool):
                raise TypeError(f"acceptance item {index} has invalid field types")
            acceptance_items.append(AcceptanceCriterion(criterion_id, description, required))
        return cls(
            name=text_field("name"),
            objective=text_field("objective"),
            constraints=string_list("constraints"),
            acceptance=tuple(acceptance_items),
            out_of_scope=string_list("out_of_scope"),
            risk_notes=string_list("risk_notes"),
        )
