"""Constrained multi-file software factory with compile, test and manifest gates."""
from __future__ import annotations
from .common import step, workflow, work_dir, workspace_reference


def build():
    def specify(ctx):
        return {"name": "generated-metrics-service", "requirements": ["pure Python", "CSV input", "JSON output", "unit tests"], "forbidden": ["absolute paths", "undeclared dependencies"]}
    def build_project(ctx):
        from ..factory import ProjectFile, SoftwareFactory
        from ..specs import AcceptanceCriterion, ProjectBrief
        brief = ProjectBrief("generated-metrics-service", "Build a tiny metrics package that parses numbers and emits deterministic summaries.",
            ("stdlib only", "paths must remain inside the target directory"),
            (AcceptanceCriterion("count", "Report item count"), AcceptanceCriterion("mean", "Report arithmetic mean")),
            ("network access", "external runtime dependencies"), ("trusted generated fixture only",))
        files = [
            ProjectFile("src/metrics_service/__init__.py", "from .core import summarize\n__all__ = ['summarize']\n"),
            ProjectFile("src/metrics_service/core.py", "def summarize(values):\n    if not values:\n        raise ValueError('values must not be empty')\n    nums = [float(value) for value in values]\n    return {'count': len(nums), 'total': sum(nums), 'mean': sum(nums) / len(nums)}\n"),
            ProjectFile("tests/test_core.py", "import unittest\nfrom metrics_service import summarize\nclass MetricsTests(unittest.TestCase):\n    def test_summary(self):\n        self.assertEqual(summarize([2, 4, 6])['count'], 3)\n        self.assertEqual(summarize([2, 4, 6])['mean'], 4.0)\n    def test_empty(self):\n        with self.assertRaises(ValueError): summarize([])\nif __name__ == '__main__': unittest.main()\n"),
            ProjectFile("README.md", "# Generated Metrics Service\n\nStdlib-only metrics summary package generated from a constrained brief.\n"),
        ]
        result = SoftwareFactory().build_project(brief, files, work_dir(ctx) / "generated-project", require_tests=True)
        gates = []
        for gate in result.gates:
            item = dict(gate)
            if item.get("path"):
                item["path"] = workspace_reference(ctx, item["path"])
            gates.append(item)
        return {"accepted": result.accepted, "files_written": list(result.files_written), "python_files_checked": result.python_files_checked,
                "tests_found": result.tests_found, "tests_ok": result.tests_ok, "compile_ok": result.compile_ok,
                "test_output": result.test_output[-2000:],
                "manifest_path": workspace_reference(ctx, result.manifest_path), "gates": gates}
    def verify(ctx):
        result = ctx.output("build_project")
        passed = result["accepted"] and result["tests_found"] == 1 and result["tests_ok"] and result["compile_ok"]
        return {"passed": passed, "criteria": {"multi_file_package": len(result["files_written"]) >= 4, "compilation": result["compile_ok"], "unit_tests": result["tests_ok"], "manifest": bool(result["manifest_path"] and (work_dir(ctx) / result["manifest_path"]).is_file())}}
    return workflow("software-factory-build-and-verify", step("specify", specify), step("build_project", build_project, depends_on=("specify",)), step("verify", verify, depends_on=("build_project",)))
