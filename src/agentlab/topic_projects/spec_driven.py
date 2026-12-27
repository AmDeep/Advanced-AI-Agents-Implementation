"""Structured brief validation and requirement-to-acceptance traceability."""
from __future__ import annotations
from .common import step, workflow


def build():
    def parse_brief(ctx):
        from ..specs import ProjectBrief
        payload = {"name": "secure-ticket-router", "objective": "Classify incoming support tickets and route high-risk requests for human review.",
            "constraints": ["no external network calls", "retain source identifiers", "never issue refunds automatically"],
            "acceptance": [{"criterion_id": "A1", "description": "All tickets receive a category"}, {"criterion_id": "A2", "description": "High-risk tickets require review"}, {"criterion_id": "A3", "description": "Outputs cite source evidence"}],
            "out_of_scope": ["actual payment execution"], "risk_notes": ["false negatives on account security"]}
        brief = ProjectBrief.from_dict(payload)
        errors = brief.validate()
        return {"brief": brief.to_dict(), "validation_errors": errors, "requirement_ids": [x.criterion_id for x in brief.acceptance]}
    def traceability(ctx):
        parsed = ctx.output("parse_brief")
        mapping = {"A1": {"module": "classification", "test": "test_category_is_present"},
                   "A2": {"module": "risk_gate", "test": "test_high_risk_requires_review"},
                   "A3": {"module": "evidence_retrieval", "test": "test_source_ids_included"}}
        return {"mapping": mapping, "unmapped_requirements": sorted(set(parsed["requirement_ids"]) - set(mapping))}
    def verify(ctx):
        parsed, trace = ctx.output("parse_brief"), ctx.output("traceability")
        passed = not parsed["validation_errors"] and not trace["unmapped_requirements"] and len(trace["mapping"]) == 3
        return {"passed": passed, "criteria": {"brief_valid": not parsed["validation_errors"], "all_requirements_mapped": not trace["unmapped_requirements"], "acceptance_test_links": len(trace["mapping"]) == 3}}
    return workflow("spec-driven-brief-traceability", step("parse_brief", parse_brief), step("traceability", traceability, depends_on=("parse_brief",)), step("verify", verify, depends_on=("traceability",)))
