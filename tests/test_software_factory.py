from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from agentlab.software_factory import (
    ArtifactManifest,
    BoundedPythonRunner,
    BriefLoader,
    BriefValidationError,
    FactoryPolicy,
    PackageGenerator,
    SoftwareDeliveryFactory,
    StaticPolicyAnalyzer,
)

ROOT = Path(__file__).resolve().parents[1]
BRIEF_PATH = ROOT / "examples/projects/software-delivery-factory/specs/brief.json"


class BriefLoaderTests(unittest.TestCase):
    def setUp(self):
        self.loader = BriefLoader()
        self.data = json.loads(BRIEF_PATH.read_text(encoding="utf-8"))

    def test_reference_brief_loads_with_six_requirements(self):
        brief = self.loader.load(BRIEF_PATH)
        self.assertEqual(brief.project_id, "riskguard")
        self.assertEqual(len(brief.requirements), 6)

    def test_path_traversal_project_identifier_is_rejected(self):
        self.data["project_id"] = "../escape"
        with self.assertRaises(BriefValidationError):
            self.loader.validate(self.data)

    def test_duplicate_requirement_ids_are_rejected(self):
        self.data["requirements"][1]["id"] = self.data["requirements"][0]["id"]
        with self.assertRaisesRegex(BriefValidationError, "IDs must be unique"):
            self.loader.validate(self.data)

    def test_duplicate_acceptance_test_mapping_is_rejected(self):
        self.data["requirements"][1]["acceptance_test"] = self.data["requirements"][0]["acceptance_test"]
        with self.assertRaisesRegex(BriefValidationError, "unique"):
            self.loader.validate(self.data)

    def test_unrecognised_brief_field_is_rejected(self):
        self.data["allow_shell"] = True
        with self.assertRaises(BriefValidationError):
            self.loader.validate(self.data)

    def test_acceptance_mapping_must_be_a_test_method(self):
        self.data["requirements"][0]["acceptance_test"] = "approve_everything"
        with self.assertRaisesRegex(BriefValidationError, r"test_\*"):
            self.loader.validate(self.data)

    def test_requirement_limit_is_enforced(self):
        brief = self.loader.validate(self.data)
        policy = FactoryPolicy(max_requirements=2)
        with self.assertRaises(BriefValidationError):
            BriefLoader(policy).validate(self.data)


class GeneratorAndStaticAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.brief = BriefLoader().load(BRIEF_PATH)
        self.generator = PackageGenerator()

    def test_plan_has_eleven_files_and_named_quality_gates(self):
        plan = self.generator.build_plan(self.brief)
        self.assertEqual(len(plan.planned_files), 11)
        self.assertIn("requirement-traceability", plan.quality_gates)
        self.assertIn("cli-contract", plan.quality_gates)

    def test_render_is_deterministic(self):
        plan = self.generator.build_plan(self.brief)
        self.assertEqual(self.generator.render(self.brief, plan), self.generator.render(self.brief, plan))

    def test_source_analyzer_accepts_reference_template(self):
        plan = self.generator.build_plan(self.brief)
        files = self.generator.render(self.brief, plan)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            SoftwareDeliveryFactory._write_files(root, files)
            result = StaticPolicyAnalyzer().analyze(root, tuple(files))
        self.assertTrue(result["passed"], result["findings"])
        self.assertEqual(result["finding_count"], 0)

    def test_source_analyzer_rejects_network_import(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src/riskguard/network.py"
            source.parent.mkdir(parents=True)
            source.write_text("import socket\n", encoding="utf-8")
            result = StaticPolicyAnalyzer().analyze(root, ("src/riskguard/network.py",))
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["rule"], "import-allowlist")

    def test_source_analyzer_rejects_process_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src/riskguard/unsafe.py"
            source.parent.mkdir(parents=True)
            source.write_text("import os\nos.system('echo unsafe')\n", encoding="utf-8")
            result = StaticPolicyAnalyzer().analyze(root, ("src/riskguard/unsafe.py",))
        self.assertFalse(result["passed"])
        self.assertIn("dangerous-call", {item["rule"] for item in result["findings"]})
        self.assertIn("import-allowlist", {item["rule"] for item in result["findings"]})

    def test_source_analyzer_rejects_path_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = StaticPolicyAnalyzer().analyze(root, ("../outside.py",))
        self.assertFalse(result["passed"])
        self.assertIn("path-containment", {item["rule"] for item in result["findings"]})

    def test_generator_enforces_output_file_budget(self):
        policy = FactoryPolicy(max_generated_files=5)
        with self.assertRaisesRegex(RuntimeError, "file count|files exceed"):
            PackageGenerator(policy).build_plan(self.brief)

    def test_generator_enforces_source_byte_budget(self):
        policy = FactoryPolicy(max_source_bytes=100)
        generator = PackageGenerator(policy)
        plan = generator.build_plan(self.brief)
        with self.assertRaisesRegex(RuntimeError, "byte budget"):
            generator.render(self.brief, plan)


class ArtifactManifestTests(unittest.TestCase):
    def test_manifest_verifies_complete_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "README.md").write_text("hello", encoding="utf-8")
            manifest = ArtifactManifest.build(root)
            (root / "artifact_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = ArtifactManifest.verify(root)
        self.assertTrue(result["passed"])
        self.assertEqual(result["checked"], 1)

    def test_manifest_detects_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "result.json").write_text('{"value": 1}', encoding="utf-8")
            manifest = ArtifactManifest.build(root)
            (root / "artifact_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (root / "result.json").write_text('{"value": 2}', encoding="utf-8")
            result = ArtifactManifest.verify(root)
        self.assertFalse(result["passed"])
        self.assertEqual(result["failure_count"], 1)

    def test_manifest_detects_unmanifested_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "one.txt").write_text("one", encoding="utf-8")
            manifest = ArtifactManifest.build(root)
            (root / "artifact_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (root / "two.txt").write_text("two", encoding="utf-8")
            result = ArtifactManifest.verify(root)
        self.assertFalse(result["passed"])
        self.assertIn("unmanifested file", {item["reason"] for item in result["failures"]})

    def test_manifest_rejects_traversing_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "artifact_manifest.json").write_text(json.dumps({
                "artifacts": [{"path": "../secret", "size_bytes": 1, "sha256": "x"}]
            }), encoding="utf-8")
            result = ArtifactManifest.verify(root)
        self.assertFalse(result["passed"])
        self.assertEqual(result["failures"][0]["reason"], "path escapes bundle")


class BoundedRunnerTests(unittest.TestCase):
    def test_runner_output_is_byte_bounded(self):
        runner = BoundedPythonRunner(FactoryPolicy(max_output_bytes=20))
        bounded = runner._bounded("x" * 50)
        self.assertLessEqual(len(bounded.encode("utf-8")), 20)

    def test_timeout_is_reported_as_a_failed_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tests = root / "tests"
            tests.mkdir()
            (tests / "test_spin.py").write_text(
                "import unittest\nclass Spin(unittest.TestCase):\n def test_spin(self):\n  while True: pass\n",
                encoding="utf-8",
            )
            runner = BoundedPythonRunner(FactoryPolicy(test_timeout_seconds=0.1, max_cpu_seconds=10))
            result = runner.test(root)
        self.assertFalse(result["passed"])
        self.assertEqual(result["summary"], "timeout")


class SoftwareDeliveryFactoryTests(unittest.TestCase):
    def test_complete_factory_produces_eight_passed_gates_and_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "release"
            result = SoftwareDeliveryFactory().run(BRIEF_PATH, output_dir=output)
            manifest = ArtifactManifest.verify(output)
            report = json.loads((output / "release_report.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["gate_count"], 8)
        self.assertEqual(result["passed_gates"], 8)
        self.assertEqual(result["tests"]["tests_run"], 14)
        self.assertEqual(result["requirement_traceability"]["mapped_count"], 6)
        self.assertTrue(manifest["passed"], manifest["failures"])
        self.assertEqual(report["status"], "passed")

    def test_non_empty_output_directory_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            (output / "keep.txt").write_text("preserve", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                SoftwareDeliveryFactory().run(BRIEF_PATH, output_dir=output)
            self.assertEqual((output / "keep.txt").read_text(encoding="utf-8"), "preserve")

    def test_public_compatibility_import_resolves_to_modular_package(self):
        from agentlab.use_cases.software_delivery_factory import SoftwareDeliveryFactory as LegacyImport
        self.assertIs(LegacyImport, SoftwareDeliveryFactory)


if __name__ == "__main__":
    unittest.main()
