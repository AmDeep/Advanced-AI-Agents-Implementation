"""Compatibility facade for the modular evaluation workbench package.

New extensions should import contracts, policies and graders from
`agentlab.evaluation_workbench`; this module remains stable for existing code.
"""
from ..evaluation_workbench import EvaluationCase, EvaluationPolicy, EvidenceRubric, EvaluationWorkbench

__all__ = ["EvaluationCase", "EvaluationPolicy", "EvidenceRubric", "EvaluationWorkbench"]
